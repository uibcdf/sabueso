"""Deck core implementation.

A deck can say why each card is in it and which candidates were left out (#58):

- ``meta["membership"]``: ``{card_id: basis}``, filled by the tools that build decks and
  by ``add(card, basis=...)``;
- ``meta["excluded"]``: ``[{candidate, reason, by?}]``, filled by ``exclude()``;
- ``meta["operations"]``: the operations that derived the deck from another one, in
  order. An operation whose parameters cannot be recorded (a Python predicate) says so,
  ``"reproducible": False``.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Callable, Dict, List

from sabueso._private.argdigest import arg_digest

from .region_requests import DEFAULT_REGION_BUDGET, receiving

ENTITY_INVENTORY_KIND = "sabueso.entity_inventory@1"


def validate_inventory_binding(metadata, pins):
    if metadata.get("kind") != ENTITY_INVENTORY_KIND:
        return
    from .card import Card
    from .errors import StorageError
    from .tile import Tile

    try:
        inventory = metadata["entity_inventory"]
        rows = inventory["rows"]
        occurrences = inventory["member_occurrences"]
        refs = metadata.get("tiles", {})
        if any(
            Tile.from_dict(value).pinned_ref() != key for key, value in refs.items()
        ):
            raise StorageError("A retained Tile is filed under a different pin.")
        origin = inventory.get("origin")
        if origin is not None and origin not in refs:
            raise StorageError("The inventory's origin Tile is missing.")
        if any(
            row.get("tile_ref") is not None and row["tile_ref"] not in refs
            for row in rows
        ):
            raise StorageError("An inventory row's Tile is missing.")
        candidates = metadata.get("candidate_cards", {})
        expected_candidates = {
            row["resolution"]["candidate_card_ref"]
            for row in rows
            if "candidate_card_ref" in row.get("resolution", {})
        }
        if set(candidates) != expected_candidates or any(
            Card.from_dict(value).pinned_ref() != key
            for key, value in candidates.items()
        ):
            raise StorageError(
                "The inventory's candidate Cards do not match their pins."
            )
        if any(row["occurrence"] != i for i, row in enumerate(rows)):
            raise StorageError("Inventory rows must retain their original position.")
        retained = [position for position in occurrences if position is not None]
        if len(occurrences) != len(pins) or len(set(retained)) != len(retained):
            raise StorageError("Inventory positions disagree with the Deck members.")
        for position, pin in zip(occurrences, pins, strict=True):
            if position is not None and (
                type(position) is not int
                or not 0 <= position < len(rows)
                or rows[position]["card_ref"] != pin
            ):
                raise StorageError(
                    "An inventory occurrence does not match its Card pin."
                )
    except (TypeError, KeyError, AttributeError) as exc:
        raise StorageError("Malformed entity inventory.") from exc


class Deck:
    """Collection of Cards with consistent operations."""

    def __repr__(self):
        from ._preview import render

        return render(self)

    def _repr_html_(self):
        from ._preview import render

        return render(self, html=True)

    def __init__(
        self, cards: List[Any] | None = None, meta: Dict[str, Any] | None = None
    ) -> None:
        self.meta = meta or {}
        self.cards = cards or []
        self._acquisition_trace = None
        self._prior_acquisition_traces = []
        self._native_query_input = None
        self._coordinate_reference = None
        self._coordinate_reference_status = None
        self.validate_entity_inventory()
        if self.meta.get("kind") == ENTITY_INVENTORY_KIND:
            self._cards = self._distinct_members(self._cards)

    def _distinct_members(self, cards, seen=None):
        seen = set() if seen is None else seen
        members = []
        for card in cards:
            if id(card) in seen:
                card = card._detached_copy()
            seen.add(id(card))
            members.append(card)
        return members

    @property
    def cards(self):
        if self._molecular_membership():
            return tuple(self._cards)
        return self._cards

    @cards.setter
    def cards(self, cards):
        if hasattr(self, "_cards") and self._molecular_membership():
            from .errors import ArgumentError

            raise ArgumentError("Use Deck methods to edit an entity inventory.")
        if self._molecular_membership():
            self._cards = list(cards)
        else:
            if not isinstance(cards, list):
                cards = list(cards)
            self._check_no_tile_members(cards)
            self._cards = cards

    def _molecular_membership(self):
        return (
            self.meta.get("kind") == ENTITY_INVENTORY_KIND
            or self.meta.get("molecular_membership") is True
        )

    def _check_molecular_cards(self, cards):
        from .card import Card
        from .errors import StorageError

        for card in cards:
            if not isinstance(card, Card) or card.meta.get("entity_type") not in {
                "protein",
                "peptide",
                "small_molecule",
                "molecular_entity",
            }:
                raise StorageError("Entity inventories contain molecular Cards.")

    @staticmethod
    def _check_no_tile_members(cards):
        from .errors import StorageError
        from .tile import Tile

        if any(isinstance(card, Tile) for card in cards):
            raise StorageError(
                "Deck members are Cards. Retain Tiles as linked captures."
            )

    def validate_entity_inventory(self):
        """Verify the typed references and position binding of an entity inventory."""
        if self._molecular_membership():
            self._check_molecular_cards(self._cards)
        else:
            self._check_no_tile_members(self._cards)
        if self.meta.get("kind") != ENTITY_INVENTORY_KIND:
            return
        validate_inventory_binding(
            self.meta, [card.pinned_ref() for card in self._cards]
        )

    def tile(self, ref=None):
        """Open a captured Tile from this Deck by pin, subject, or original entry."""
        from .errors import RecordNotFoundError, ResolverError, StorageError
        from .tile import Tile

        refs = self.meta.get("tiles", {})
        ref = (
            ref
            or self.meta.get("origin_tile_ref")
            or self.meta.get("entity_inventory", {}).get("origin")
        )
        if ref in refs:
            tile = Tile.from_dict(refs[ref])
            if tile.pinned_ref() != ref:
                raise StorageError(
                    "The captured Tile does not match its Deck reference."
                )
            return tile
        if isinstance(ref, str) and "@" not in ref:
            matching = [
                pin
                for pin, record in refs.items()
                if ref in (record["subject_ref"], record["id"])
            ]
            if len(matching) == 1:
                return self.tile(matching[0])
            if matching:
                raise ResolverError(
                    "The Deck holds several revisions of this Tile. Use its pin."
                )
        raise RecordNotFoundError("This Deck has no matching captured Tile.")

    @arg_digest()
    def candidate_card(self, ref, skip_digestion=False):
        """Read a candidate's exact Card from the Deck's identity comparison."""
        from .card import Card
        from .errors import RecordNotFoundError, StorageError

        payload = self.meta.get("candidate_cards", {}).get(ref)
        if payload is None:
            raise RecordNotFoundError("This Deck has no candidate Card at that pin.")
        card = Card.from_dict(payload)
        if card.pinned_ref() != ref:
            raise StorageError("The captured candidate Card does not match its pin.")
        return card

    @property
    def acquisition_trace(self) -> Dict[str, Any] | None:
        """Original ligand/disease-deck intake, separate from its scientific payload.

        Save the original runtime sidecar beside the deck. Payload-only readers
        and ordinary deck operations acquire nothing and do not create a trace.
        """
        from copy import deepcopy

        return deepcopy(self._acquisition_trace)

    @property
    def acquisition_traces(self) -> List[Dict[str, Any]]:
        """Available runtime traces in order, including earlier ligand acquisitions.

        Save these separately. Reopening a Deck restores its scientific
        history but cannot recreate observations of runtime source access.
        """
        traces = deepcopy(self._prior_acquisition_traces)
        if self._acquisition_trace is not None:
            traces.append(self.acquisition_trace)
        return traces

    @arg_digest()
    def explore(self, skip_digestion=False):
        """Capture ordered occurrences, original metadata and source-free Card readers."""
        from .deck_exploration import DeckExplorer

        return DeckExplorer(self)

    @arg_digest()
    def access(self, skip_digestion=False):
        """Typed finite Deck member pages over one detached captured context."""
        return self.explore().access

    def plan_enrichment(self, **options):
        """Preview one request per exact Card, with one row per selected member."""
        from .deck_enrichment import plan

        return plan(self, options)

    def enrich(self, **options):
        """Return a new Deck. Select by card_type or zero-based member_indices."""
        from .deck_enrichment import apply

        return apply(self, "enrich", options)

    def prune(self, **options):
        """Project selected Cards locally and retain the original inventory order."""
        from .deck_enrichment import apply

        return apply(self, "prune", options)

    def refresh(self, **options):
        """Refresh selected Cards from their sources, retaining membership and Tiles."""
        from .deck_enrichment import apply

        return apply(self, "refresh", options)

    def get(self, **options):
        """Read named scientific properties across members or native molecules."""
        from .molecular_query import get

        return get(self, **options)

    @arg_digest()
    def describe_property(self, property_name, *, card_type=None):
        """Describe a molecular getter without opening individual Deck members."""
        from .property_catalog import describe

        return describe(property_name, "cards", card_type)

    @arg_digest()
    def list_properties(self, *, card_type=None, include_aliases=False):
        """Return the molecular getter names for the Deck or specified Card type."""
        from .molecular_properties import property_names

        return property_names("cards", card_type, include_aliases=include_aliases)

    def query(self, **options):
        """Capture Deck inputs and optional molecule bindings for repeated reads."""
        from .molecular_query import MolecularQuery

        return MolecularQuery(self, **options)

    @property
    def proteins(self):
        """Scientific property shortcuts for proteins."""
        from .molecular_query import ProteinQueries

        return ProteinQueries(self)

    @property
    def small_molecules(self):
        """Scientific property shortcuts for small molecules."""
        from .molecular_query import SmallMoleculeQueries

        return SmallMoleculeQueries(self)

    def add(self, card: Any, basis: Dict[str, Any] | None = None) -> None:
        """Add a card; ``basis`` records why it belongs (a query, a rule, a curator)."""
        self.extend([card])
        if basis is not None:
            self.meta.setdefault("membership", {})[card.id] = basis

    def basis(self, card_id: str) -> Dict[str, Any] | None:
        """Why a card is in the deck, when that was recorded."""
        return (self.meta.get("membership") or {}).get(card_id)

    def exclude(self, candidate: str, reason: str, by: str | None = None) -> None:
        """Leave a candidate out, with the reason. The card is removed if present."""
        if not reason:
            from .errors import SchemaError

            raise SchemaError("An exclusion needs its reason.")
        kept = [i for i, card in enumerate(self.cards) if card.id != candidate]
        self._cards = [self.cards[i] for i in kept]
        if self.meta.get("kind") == ENTITY_INVENTORY_KIND:
            inventory = self.meta["entity_inventory"]
            inventory["member_occurrences"] = [
                inventory["member_occurrences"][i] for i in kept
            ]
        (self.meta.get("membership") or {}).pop(candidate, None)
        record = {"candidate": candidate, "reason": reason}
        if by:
            record["by"] = by
        self.meta.setdefault("excluded", []).append(record)

    def _derived(
        self,
        cards: List[Any],
        operation: str,
        parameters: Dict[str, Any] | None = None,
        reproducible: bool = True,
        **extra: Any,
    ) -> "Deck":
        """A deck derived from this one: membership kept for the cards it holds, and
        the operation appended to ``meta["operations"]``."""
        meta = {k: v for k, v in self.meta.items() if k != "membership"}
        membership = self.meta.get("membership") or {}
        kept = {c.id: membership[c.id] for c in cards if c.id in membership}
        if kept:
            meta["membership"] = kept
        step: Dict[str, Any] = {"operation": operation, "parameters": parameters or {}}
        if not reproducible:
            step["reproducible"] = False
        meta["operations"] = [*self.meta.get("operations", []), step]
        if self.meta.get("kind") == ENTITY_INVENTORY_KIND:
            from collections import defaultdict, deque

            inventory = deepcopy(self.meta["entity_inventory"])
            indices = defaultdict(deque)
            for card, position in zip(
                self._cards, inventory["member_occurrences"], strict=True
            ):
                indices[id(card)].append(position)
            inventory["member_occurrences"] = [
                indices[id(card)].popleft() for card in cards
            ]
            meta["entity_inventory"] = inventory
        meta.update(extra)
        derived = Deck(list(cards), meta=meta)
        derived._native_query_input = self._native_query_input
        derived._coordinate_reference = self._coordinate_reference
        derived._coordinate_reference_status = self._coordinate_reference_status
        return derived

    @receiving
    @arg_digest()
    def explain(
        self,
        card_id: str,
        skip_digestion: bool = False,
        *,
        structure_ref: str | None = None,
        relationship_id: str | None = None,
        regions: Any = None,
        region_budget=DEFAULT_REGION_BUDGET,
        include_fragments: bool = False,
        group_by: Any = None,
        residue_maps: Any = None,
        reference: str | None = None,
    ) -> Dict[str, Any]:
        """Why a card is in this deck (#91): its membership basis (the rule, and the
        statements that brought it, with their SourceAssertions when the tool that
        built the deck recorded them), the deck's rule and origin, and the operations
        that derived the deck. A card that was left out says why.

        With ``structure_ref="pdb:1SUX"``, explain that protein's structure in the
        structural inventory instead: its state, group or exclusion, named rules,
        stored relationship inputs and supporting SourceAssertions, all pinned to the
        cards read. The remaining keyword options are those of
        ``structure_inventory`` and must match the inventory being explained.
        ``relationship_id`` selects an exact retained declaration when a PDB
        reference has multiple relationships. Without it, ambiguity and every
        original candidate are reported. Nothing is fetched or silently selected;
        a historical explanation uses a deck loaded by its pinned reference."""
        if relationship_id is not None and (
            not isinstance(relationship_id, str) or not relationship_id.strip()
        ):
            from .errors import ArgumentError

            raise ArgumentError("relationship_id requires a nonempty exact record id.")
        if structure_ref is not None:
            from .structure_explanation import explain_structure_inventory

            inventory = self.structure_inventory(
                regions=regions,
                region_budget=region_budget,
                include_fragments=include_fragments,
                group_by=group_by,
                residue_maps=residue_maps,
                reference=reference,
                skip_digestion=True,
            )
            from .region_requests import normalize

            regions, _ = normalize(
                regions,
                [c for c in self.cards if c.meta.get("entity_type") == "protein"],
                region_budget=region_budget,
                allow_mapping=True,
            )
            return explain_structure_inventory(
                self.cards,
                card_id,
                structure_ref,
                inventory,
                relationship_id=relationship_id,
                regions=regions,
                include_fragments=include_fragments,
                residue_maps=residue_maps,
                reference=reference,
            )
        if (
            relationship_id is not None
            or regions is not None
            or include_fragments
            or group_by is not None
            or residue_maps is not None
            or reference is not None
        ):
            from .errors import ArgumentError

            raise ArgumentError(
                argument="structure_ref",
                value=structure_ref,
                caller="Deck.explain",
                reason="inventory options require a structure_ref",
            )
        basis = self.basis(card_id)
        excluded = [
            e for e in self.meta.get("excluded") or [] if e["candidate"] == card_id
        ]
        result = {
            "card_id": card_id,
            "in_deck": any(c.id == card_id for c in self.cards),
            "basis": basis,
            "excluded": excluded or None,
            "deck": {
                k: self.meta.get(k)
                for k in ("kind", "rule", "from", "predicates", "disease", "protein")
                if self.meta.get(k) is not None
            },
            "operations": self.meta.get("operations") or [],
        }
        if self.meta.get("kind") in ("disease_targets", "disease_drugs"):
            from .disease_deck_support import explain_support

            result["support"] = explain_support(self, card_id)
        return result

    @arg_digest()
    def expand(
        self,
        predicate: Any,
        limit: int = 50,
        options: Dict[str, Dict[str, Any]] | None = None,
        terms: str | None = None,
        skip_digestion: bool = False,
    ) -> "Deck":
        """Deck of the entities every card of this deck relates to by ``predicate``
        (``relationship_expansion@1``, #91); see ``sabueso.expand``."""
        from sabueso.tools.navigate import _expand

        return _expand(self.cards, predicate, limit, options or {}, terms)

    @arg_digest()
    def terms(self, use: str, skip_digestion: bool = False) -> Dict[str, Any]:
        """What the sources of the deck's knowledge state about ``use``, card by card
        (``terms_propagation@1``, #29). Disease decks with portable support include
        their input and native statements (``disease_deck_terms@1``). Not legal advice."""
        from .terms import terms_report

        if self.meta.get("kind") in ("disease_targets", "disease_drugs"):
            from .disease_deck_support import terms_for_support

            support_report = terms_for_support(self, use)
            if support_report is not None:
                return support_report

        return terms_report(self.cards, use)

    @arg_digest()
    def admissible(self, use: str, skip_digestion: bool = False) -> "Deck":
        """The cards all of whose knowledge has a source allowed for ``use``. The others
        are excluded with the reason (``partially_admissible``, ``not_admissible``), and
        the operation is recorded (#29). Disease decks require all embedded support
        to be admissible, then retain only whole admissible member cards under
        ``disease_deck_admission@1``. Unknown shared terms refuse the operation."""
        if (
            self.meta.get("kind") in ("disease_targets", "disease_drugs")
            and isinstance(self.meta.get("support"), dict)
            and self.meta["support"].get("format") == "sabueso.disease_deck_support@1"
        ):
            from .disease_deck_admission import admit

            return admit(self, use)
        report = self.terms(use)
        status = {c["card_id"]: c["status"] for c in report["cards"]}
        kept = [c for c in self.cards if status.get(c.id) == "complete"]
        deck = self._derived(kept, "admissible", {"use": use, "rule": report["rule"]})
        for card in self.cards:
            if status.get(card.id) != "complete":
                deck.exclude(
                    card.id,
                    "partially_admissible"
                    if status.get(card.id) == "partial"
                    else "not_admissible",
                    by=report["rule"],
                )
        return deck

    def snapshot_id(self) -> str:
        """Content address of the deck: its meta and the pinned state of each card."""
        from .snapshot import deck_snapshot_id

        return deck_snapshot_id(self.meta, [c.pinned_ref() for c in self.cards])

    def extend(self, cards: List[Any]) -> None:
        cards = list(cards)
        if self._molecular_membership():
            self._check_molecular_cards(cards)
        else:
            self._check_no_tile_members(cards)
        if self.meta.get("kind") == ENTITY_INVENTORY_KIND:
            cards = self._distinct_members(cards, {id(card) for card in self._cards})
            self.meta["entity_inventory"]["member_occurrences"].extend(
                [None] * len(cards)
            )
        self._cards.extend(cards)

    def filter(self, predicate: Callable[[Any], bool]) -> "Deck":
        """Cards for which ``predicate`` is true. A Python predicate cannot be recorded,
        so the operation is marked as not reproducible from the deck alone."""
        return self._derived(
            [c for c in self.cards if predicate(c)],
            "filter",
            {"predicate": getattr(predicate, "__name__", "custom")},
            reproducible=False,
        )

    def sort(self, key: str, reverse: bool = False) -> "Deck":
        """Sort cards by the resolved value at field path ``key``.

        Cards without a value for ``key`` keep their relative order and go last.
        """

        def value(card: Any) -> Any:
            node = card.get(key)
            if isinstance(node, dict) and "value" in node:
                return node["value"]
            return node

        present = [c for c in self.cards if value(c) is not None]
        missing = [c for c in self.cards if value(c) is None]
        ordered = sorted(present, key=value, reverse=reverse) + missing
        return self._derived(ordered, "sort", {"key": key, "reverse": reverse})

    def in_lineage(self, taxon: str) -> "Deck":
        """Cards whose organism is ``taxon`` or descends from it (#54).

        ``taxon`` is a name as UniProt states lineages (``"Trypanosomatida"``,
        ``"Metazoa"``). Cards whose lineage is not stated are left out, and listed in
        the new deck's ``meta["lineage_not_stated"]``: not stated is not "outside".
        """

        def value(card: Any, path: str) -> Any:
            node = card.get(path)
            return node.get("value") if isinstance(node, dict) else node

        kept, unknown = [], []
        for card in self.cards:
            lineage = value(card, "annotations.lineage")
            if lineage is None:
                unknown.append(card.id)
            elif taxon in lineage or value(card, "annotations.organism") == taxon:
                kept.append(card)
        extra = {"lineage_not_stated": unknown} if unknown else {}
        return self._derived(kept, "in_lineage", {"taxon": taxon}, **extra)

    def group_by(self, key: str) -> Dict[Any, "Deck"]:
        """Decks of the cards that share the resolved value at field path ``key``, e.g.
        ``"annotations.organism"`` or ``"annotations.taxon_id"``. Cards without a value
        are grouped under None."""
        members: Dict[Any, List[Any]] = {}
        for card in self.cards:
            node = card.get(key)
            value = node.get("value") if isinstance(node, dict) else node
            if isinstance(value, list):
                value = tuple(value)
            members.setdefault(value, []).append(card)
        return {
            value: self._derived(
                cards,
                "group_by",
                {
                    "key": key,
                    "value": list(value) if isinstance(value, tuple) else value,
                },
            )
            for value, cards in members.items()
        }

    @arg_digest()
    def group_by_rank(
        self, rank: str, skip_digestion: bool = False
    ) -> Dict[Any, "Deck"]:
        """Decks of the cards whose organism falls in the same taxon of ``rank`` (e.g.
        ``"genus"``, ``"family"``), from NCBI Taxonomy (``annotations.taxonomy``, #67).
        Cards without that information, or without a taxon of that rank, are grouped
        under None."""
        wanted = rank.lower()
        members: Dict[Any, List[Any]] = {}
        for card in self.cards:
            node = card.get("annotations.taxonomy")
            taxonomy = node.get("value") if isinstance(node, dict) else None
            key = None
            if taxonomy:
                chain = [*taxonomy.get("ancestors", []), taxonomy]
                key = next(
                    (t.get("name") for t in chain if (t.get("rank") or "") == wanted),
                    None,
                )
            members.setdefault(key, []).append(card)
        return {
            key: self._derived(cards, "group_by_rank", {"rank": wanted, "value": key})
            for key, cards in members.items()
        }

    def identity_audit(self) -> Dict[str, Any]:
        """Redundant entries, strain variants and paralogs among the deck's protein
        cards (rule ``protein_identity_audit@1``, #55). Nothing is merged: each finding
        states its basis, and ``possibly_same_as`` is a flag for review."""
        from .identity_audit import audit, basis_of_card, derivation

        proteins = [c for c in self.cards if c.meta.get("entity_type") == "protein"]
        return {
            "findings": audit(basis_of_card(c) for c in proteins),
            "derivation": derivation(),
        }

    @arg_digest()
    def unique_names(
        self, return_cards: bool = False, skip_digestion: bool = False
    ) -> Any:
        """The distinct names the deck's cards carry (canonical names, synonyms,
        abbreviations and gene names), sorted, as ``numpy.unique`` gives distinct
        values; spellings that differ only in case, spaces or hyphens are one name.

        With ``return_cards=True``, also the ids of the distinct cards that carry each
        name: ``names, cards = deck.unique_names(return_cards=True)``. A shared name
        never joins cards; see ``sabueso.core.names`` (rule ``unique_names@1``)."""
        from .names import unique_names

        return unique_names(self.cards, return_cards=return_cards)

    @receiving
    @arg_digest()
    def structure_inventory(
        self,
        regions: Any = None,
        include_fragments: bool = False,
        group_by: Any = None,
        residue_maps: Any = None,
        reference: str | None = None,
        skip_digestion: bool = False,
        *,
        region_budget=DEFAULT_REGION_BUDGET,
    ) -> Dict[str, Any]:
        """The experimental structures of the deck's protein cards, side by side and
        grouped by state (rule ``structure_inventory@3``); see
        ``sabueso.core.structures.structure_inventory``.

        - ``regions``: one region (UniProt positions and ``[begin, end]`` ranges) for
          every card, or ``{card_id: region}``.
        - ``group_by``: the keys of a group (default: every state key), e.g.
          ``("method", "coverage", "sequence", "ligands:interest", "substitutions")``.
        - ``residue_maps`` and ``reference``: ``{card_id: {position: reference
          position}}``, placing substitutions in an original source-backed reference
          Card's numbering. Supplied mappings must be one-to-one and in bounds;
          they do not establish molecular identity.

        Unplaced declarations retain their original records and admission reasons.
        Protein card ids must be distinct; equal ids cannot identify separate rows.
        ``region_budget`` bounds raw terms and total distinct requested positions
        across protein Cards (default 100,000). Raise it or explicitly pass None
        to remove the workload ceiling; reference/scientific checks still apply.
        """
        from .structures import structure_inventory

        proteins = [c for c in self.cards if c.meta.get("entity_type") == "protein"]
        if reference is not None and reference not in {c.id for c in proteins}:
            from .errors import ArgumentError

            raise ArgumentError(
                argument="reference",
                value=reference,
                caller="Deck.structure_inventory",
                reason="expected the card id of a protein card of the deck",
            )
        return structure_inventory(
            proteins,
            regions=regions,
            region_budget=region_budget,
            include_fragments=include_fragments,
            group_by=group_by,
            residue_maps=residue_maps,
            reference=reference,
        )

    def ids(self) -> List[str]:
        return [c.id for c in self.cards]

    def intersect(self, other: "Deck") -> "Deck":
        """Cards of this deck whose id is also in ``other`` (same entity, same anchor)."""
        wanted = set(other.ids())
        return self._derived(
            [c for c in self.cards if c.id in wanted],
            "intersect",
            {"other": sorted(wanted)},
        )

    def difference(self, other: "Deck") -> "Deck":
        """Cards of this deck whose id is not in ``other``."""
        unwanted = set(other.ids())
        return self._derived(
            [c for c in self.cards if c.id not in unwanted],
            "difference",
            {"other": sorted(unwanted)},
        )

    def map(self, fn: Callable[[Any], Any]) -> List[Any]:
        return [fn(c) for c in self.cards]

    def compare(self, other: "Deck", key_fields: List[str]) -> Dict[str, Any]:
        """Each deck's cards reduced to ``key_fields`` (digested by ``Card.extract``)."""
        return {
            "self": self.map(lambda c: c.extract(key_fields)),
            "other": other.map(lambda c: c.extract(key_fields)),
        }

    @arg_digest()
    def summarize(
        self, fields: List[str], skip_digestion: bool = False
    ) -> List[Dict[str, Any]]:
        return [c.extract(fields, skip_digestion=True) for c in self.cards]

    def to_list(self) -> List[Dict[str, Any]]:
        return [c.to_dict() for c in self.cards]

    def to_jsonl(self, path: str) -> None:
        from sabueso.tools.deck.storage import save_deck_jsonl

        save_deck_jsonl(self, path)

    def to_sqlite(
        self, path: str, table: str = "cards", id_field: str | None = None
    ) -> None:
        from sabueso.tools.deck.storage import save_deck_sqlite

        save_deck_sqlite(self, path, table=table, id_field=id_field)

    @classmethod
    def from_jsonl(cls, path: str) -> "Deck":
        from sabueso.tools.deck.storage import _read_deck_jsonl

        from .card import Card

        meta, cards = _read_deck_jsonl(path)
        return cls([Card.from_dict(data) for data in cards], meta=meta)

    @classmethod
    def from_sqlite(cls, path: str, table: str = "cards") -> "Deck":
        from sabueso.tools.deck.storage import _read_deck_sqlite

        from .card import Card

        meta, cards = _read_deck_sqlite(path, table=table)
        return cls([Card.from_dict(data) for data in cards], meta=meta)
