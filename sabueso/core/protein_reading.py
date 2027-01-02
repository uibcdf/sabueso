"""A local reading over pinned molecular inputs, alongside an unchanged KnowledgePacket."""

from collections import defaultdict
from copy import deepcopy
from html import escape

from sabueso._private.argdigest import arg_digest

from .deck import Deck
from .errors import ArgumentError, StorageError
from .molecular_properties import property_names
from .molecular_query import _properties
from .packets import KnowledgePacket, as_stated, compose_packet
from .reading_inputs import capture_groups, inventory, select_roles, validate_inventory
from .reading_values import encode, restore
from .snapshot import deck_snapshot_id
from .tile import FORMAT as PDB_ENTRY_FORMAT
from .tile import Tile

LEGACY = "sabueso.protein_reading@1"
FORMAT = "sabueso.protein_reading@2"
ROLES = ("subject", "comparator")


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
    return answers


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


def _assay_pairs(answers, profile_indices):
    """Only align the source-backed form and reported endpoint, never assay conditions."""
    endpoints = {}
    unknown = {role: [] for role in ROLES}
    for role in ROLES:
        answer = answers[role]["ligand_profiles"]
        for i in profile_indices[role]:
            for j, row in enumerate(answer["value"][i]["ligand_measurements"]):
                pointer = {"profile_index": i, "measurement_index": j}
                endpoint = row.get("type")
                if not isinstance(endpoint, str) or not endpoint.strip():
                    unknown[role].append(pointer)
                    continue
                sides = endpoints.setdefault(endpoint, {key: [] for key in ROLES})
                sides[role].append(pointer)
    return {
        "endpoints": [
            {
                "endpoint": endpoint,
                **sides,
                "scope": "both"
                if all(sides.values())
                else "subject_only"
                if sides["subject"]
                else "comparator_only",
            }
            for endpoint, sides in sorted(endpoints.items())
        ],
        "unknown_endpoint": unknown,
    }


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
    if answer["property_name"] == "ligand_profiles" and isinstance(value, list):
        _, unresolved = _profile_index(value)
        summary["unresolved_profiles"] = len(unresolved)
        summary["anchored_profiles"] = len(value) - len(unresolved)
    if answer["property_name"] == "oligomeric_state":
        summary["states"] = [row["state"] for row in value or []]
    return summary


def _compare_ligands(answers):
    profiles = {
        role: _profile_index(answers[role]["ligand_profiles"]["value"] or [])
        for role in ROLES
    }
    anchors = sorted(set(profiles["subject"][0]) | set(profiles["comparator"][0]))
    ligands = {
        "basis": "source_backed_exact_inchikey",
        "profiles": [
            {
                "anchor": key,
                **{role: profiles[role][0].get(key, []) for role in ROLES},
            }
            for key in anchors
        ],
        "unresolved": {role: profiles[role][1] for role in ROLES},
        "assay_scope": "reported_endpoint_only",
    }
    for pair in ligands["profiles"]:
        pair.update(_assay_pairs(answers, pair))
    return ligands


def _comparison(cards, query, answers, mapping):
    """Index the two original answer axes. Absence on one side stays scoped to its capture."""
    diff = cards[0].compare_knowledge(
        cards[1], residue_map=mapping, comparison_rule="card_knowledge_diff@2"
    )
    result = {
        "rule": "protein_property_comparison@2",
        "card_diff": as_stated(diff),
        "properties": {
            name: {role: _summary(answers[role][name]) for role in ROLES}
            for name in answers["subject"]
        },
        "position_pairs": None,
    }
    if "ligand_profiles" in answers["subject"]:
        result["ligands"] = _compare_ligands(answers)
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


def capture(
    query,
    first,
    second,
    flags,
    *,
    ligand,
    ligand_deck,
    tiles,
    mapping,
    input_deck,
    molecular_system,
    coordinate_source,
    group_indices,
    previous=None,
):
    from .ligand_selection import check, prepare

    first, second, roles = select_roles(query, input_deck, first, second)
    cards, ligand_deck, tiles, mapping = _inputs(
        first, second, ligand_deck, tiles, mapping
    )
    keys = (
        _properties("cards", property_names("cards", "protein"), flags) if flags else ()
    )
    check(keys, ligand)
    ligand, ligand_deck = prepare(ligand, ligand_deck)
    groups, group_types = encode(
        capture_groups(
            input_deck,
            cards,
            molecular_system,
            coordinate_source,
            group_indices,
            ligand,
            ligand_deck,
        )
    )
    if previous is None:
        packet = compose_packet(query, *cards)
        answers = {role: {} for role in packet.entities}
        types = {role: {} for role in packet.entities}
        refresh = keys
    else:
        from .effect_properties import REPORTS

        packet = previous.packet
        answers = previous.answers
        types = deepcopy(previous._deck.meta["answer_types"])
        refresh = [key for key in keys if key in REPORTS or key == "site_effects"]
        if groups is not None:
            axes = (
                "group_index",
                "molecule_index",
                "chain_index",
                "reference",
                "reference_position",
                "role",
                "protein_ref",
                "coordinate",
                "status",
            )
            for old, new in zip(previous._deck.meta["groups"], groups, strict=True):
                if any(old.get(k) != new.get(k) for k in axes):
                    raise ArgumentError(
                        "Native observations no longer match the captured positions."
                    )
    for role, card in zip(ROLES, cards):
        for key, answer in _read(card, ligand_deck, refresh, ligand).items():
            answers[role][key], types[role][key] = encode(answer)
    comparison = (
        _comparison(cards, query, answers, mapping) if len(cards) == 2 else None
    )
    members = cards + ([] if ligand_deck is None else list(ligand_deck.cards))
    records = {tile.pinned_ref(): tile.to_dict() for tile in tiles}
    for source in (input_deck, ligand_deck):
        if source is not None:
            for pin in source.meta.get("tiles", {}):
                records[pin] = source.tile(pin).to_dict()
    meta = {
        "kind": FORMAT,
        "input_deck": inventory(input_deck, roles, members),
        "groups": groups,
        "group_types": group_types,
        "answer_types": types,
        "packet": packet.to_dict(),
        "packet_snapshot": packet.snapshot_id(),
        "properties": list(keys),
        "ligand_ref": ligand,
        "answers": answers,
        "comparison": comparison,
        "attribution": packet.attribution,
        "acquisitions": {
            "proteins": {role: c.acquisition_trace for role, c in zip(ROLES, cards)},
            "ligand_deck": ligand_deck.acquisition_traces
            if ligand_deck is not None
            else [],
            "input_deck": input_deck.acquisition_traces
            if input_deck is not None
            else [],
        },
        "ligands": None
        if ligand_deck is None
        else {
            "meta": deepcopy(ligand_deck.meta),
            "snapshot": ligand_deck.snapshot_id(),
            "count": len(ligand_deck.cards),
        },
        "tiles": records,
        "related_tiles": [tile.pinned_ref() for tile in tiles],
    }
    if previous is not None:
        from .reading_ligands import changes

        meta["attribution"] = previous.attribution
        for key in ("proteins", "input_deck"):
            meta["acquisitions"][key] = deepcopy(
                previous._deck.meta["acquisitions"][key]
            )
        meta["ligand_changes"] = changes(previous, answers)
    return ProteinReading._from_owned(
        Deck([c._detached_copy() for c in members], meta), packet
    )


class ProteinReading:
    """Packet and original detailed answers, saved atomically as a named Deck revision."""

    def __init__(self, deck, packet=None):
        # A caller may still hold and mutate an explicitly supplied Deck or packet.
        deck, packet = deepcopy((deck, packet))
        self._initialize(deck, packet)

    @classmethod
    def _from_owned(cls, deck, packet=None, *, verified_snapshot=None):
        """Adopt freshly constructed inputs. Storage has already checked its digest."""
        reading = cls.__new__(cls)
        reading._initialize(deck, packet, verified_snapshot=verified_snapshot)
        return reading

    def _initialize(self, deck, packet, *, verified_snapshot=None):
        data = deck.meta
        if data.get("kind") not in (LEGACY, FORMAT):
            raise StorageError("Expected a saved protein reading.")
        self._deck = deck
        self._packet = packet or KnowledgePacket(data["packet"])
        if self._packet.snapshot_id() != data["packet_snapshot"]:
            raise StorageError("The protein reading does not match its packet.")
        entities = self._packet.entities
        n = len(entities)
        if n not in (1, 2) or len(deck.cards) < n or set(entities) != set(ROLES[:n]):
            raise StorageError("Missing protein role in a saved reading.")
        pins = [card.pinned_ref() for card in deck.cards]
        self._cards_by_pin = dict(zip(pins, deck.cards))
        for i, role in enumerate(ROLES[:n]):
            if pins[i] != entities[role]["ref"]:
                raise StorageError("A protein does not match its packet role.")
        ligands = data["ligands"]
        legacy = data["kind"] == LEGACY
        count = (
            0
            if ligands is None
            else len(deck.cards) - n
            if legacy
            else ligands["count"]
        )
        self._end = n + count
        if (
            count < 0
            or self._end > len(deck.cards)
            or (
                ligands is not None
                and deck_snapshot_id(ligands["meta"], pins[n : self._end])
                != ligands["snapshot"]
            )
        ):
            raise StorageError("The ligand Deck does not match its snapshot.")
        validate_inventory(pins, data.get("input_deck"), entities, self._end)
        self._roles = ROLES[:n]
        if set(data["answers"]) != set(entities) or len(data["properties"]) != len(
            set(data["properties"])
        ):
            raise StorageError(
                "The reading and packet have different roles or repeated properties."
            )
        for group in data.get("groups") or ():
            role = group.get("role")
            if group["status"] == "mapped":
                if (
                    role not in entities
                    or group["protein_ref"] != entities[role]["ref"]
                ):
                    raise StorageError(
                        "A local observation does not match its protein role."
                    )
            elif role is not None:
                raise StorageError(
                    "An unassigned group cannot identify a protein role."
                )
        for pin in set(data["related_tiles"]) | set(data["tiles"]):
            if (
                pin not in data["tiles"]
                or Tile.from_dict(data["tiles"][pin]).pinned_ref() != pin
            ):
                raise StorageError("A related Tile does not match its pin.")
        for role, entity in entities.items():
            cells = data["answers"][role]
            if set(cells) != set(data["properties"]) or any(
                answer["property_name"] != key or answer["subject_ref"] != entity["ref"]
                for key, answer in cells.items()
            ):
                raise StorageError(
                    "A saved answer does not match its property and protein role."
                )
            if not legacy:
                kinds = data["answer_types"][role]
                if set(kinds) != set(cells) or any(
                    not tag or tag[0] != "PropertyAnswer" for tag in kinds.values()
                ):
                    raise StorageError("Missing types for a saved answer.")

        self._snapshot = verified_snapshot or deck_snapshot_id(data, pins)

    @property
    def input_deck(self):
        """The original inventory, including all non-role members and its Tiles."""
        original = self._deck.meta.get("input_deck")
        if original is not None:
            return Deck(
                [self._deck.cards[i]._detached_copy() for i in original["members"]],
                deepcopy(original["meta"]),
            )

    @property
    def role_indices(self):
        """Original zero-based member indices for each role, including repeats."""
        original = self._deck.meta.get("input_deck")
        return deepcopy(original["roles"]) if original else None

    @property
    def groups(self):
        """Detached observations in requested local group order, or None if unasked."""
        data = self._deck.meta
        return restore(data.get("groups"), data.get("group_types"))

    def list_properties(self):
        """Property names recorded for each protein role."""
        return tuple(self._deck.meta["properties"])

    def get(self, *, role="subject", output="value", **properties):
        """Read only captured answers without invoking a source or a Card reader."""
        from sabueso._private.argdigest.argument.output import digest_output
        from sabueso._private.argdigest.argument.role import digest_role

        role = digest_role(role)
        output = digest_output(output)
        data = self._deck.meta
        if role not in self._packet.entities:
            raise ArgumentError("No comparator was captured.")
        if data["kind"] == LEGACY:
            raise StorageError(
                "This legacy reading lacks type annotations. Use reading.answers for the original JSON values."
            )
        keys = _properties("cards", property_names("cards", "protein"), properties)
        results = {}
        for key in keys:
            if key not in data["answers"][role]:
                raise ArgumentError(
                    f"{key} was not captured. Check reading.list_properties()."
                )
            cell = restore(data["answers"][role][key], data["answer_types"][role][key])
            results[key] = {"both": cell, "value": cell.value, "source": cell.sources}[
                output
            ]
        return results[keys[0]] if len(keys) == 1 else results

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
            members = self._deck.cards[len(self._packet.entities) : self._end]
            return Deck([c._detached_copy() for c in members], deepcopy(data["meta"]))

    @property
    def tiles(self):
        data = self._deck.meta
        return tuple(
            Tile.from_dict(data["tiles"][pin]) for pin in data["related_tiles"]
        )

    def assays(
        self,
        *,
        role=None,
        ligand_ref=None,
        endpoint=None,
        pubmed=None,
        assay_description=None,
        assay_variant=None,
    ):
        """Inspect individual measurements from captured ligand profiles.

        Omit role to inspect all captured proteins. A ligand reference selects
        its entire profile, including other tested records of the verified form.
        Check the original measurement, sources and other_role pointers in each
        row. Use explain() for coverage and source overlap within each protein.
        When another profile has a verified citation to the same article
        and endpoint, next_steps offers a wider local query.
        """
        from .reading_assays import assays

        return assays(
            self,
            role=role,
            ligand_ref=ligand_ref,
            endpoint=endpoint,
            pubmed=pubmed,
            assay_description=assay_description,
            assay_variant=assay_variant,
        )

    def assay_variants(self, **filters):
        """Check structured assay substitutions against the captured canonical sequence.

        Use the filters of assays(). Capture ligand_profiles and canonical_sequence,
        and include sequence_changes to inspect matching UniProt annotations.
        The returned rows keep both the source text and the sequence comparison.
        """
        from .reading_variants import variants

        return variants(self, self.assays(**filters))

    def assay_constructs(self, pdb_entry=None, **filters):
        """Compare each verified assay substitution with the deposited protein chains.

        Use a PDB entry Tile retained in this reading. Omit it when exactly
        one entry is present. The filters are those of assay_variants().
        Each measurement retains its original scope and separate site records.
        """
        from .reading_constructs import constructs

        return constructs(self, pdb_entry, filters)

    def at_positions(self, positions, *, role="subject"):
        """Locate saved observations on one role's canonical sequence.

        Capture canonical_sequence and the properties of interest first.
        Use "active" with reported_sites to select the annotated positions.
        The group pointers cover only the groups recorded with this reading.
        """
        from .protein_positions import saved_positions

        return saved_positions(self, positions, role)

    def paired_positions(self):
        """Read both sides of the explicitly supplied residue map in map order."""
        from .protein_positions import paired_positions

        return paired_positions(self)

    def plan_ligand_deck(
        self,
        *,
        role=None,
        ligand_scope="tested_and_sites",
        endpoint=None,
        ligand_refs=None,
        limit=None,
        retry=False,
    ):
        """Preview unique chemical records for the captured ligand profiles without I/O.

        Select tested forms, reported site components or both. Choose "enzyme"
        separately for BRENDA and SABIO-RK compounds. The limit counts
        distinct provider records across the selected roles. Previously unsuccessful
        lookups require an explicit retry.
        """
        from .reading_ligands import plan_for

        return plan_for(
            self,
            role=role,
            ligand_scope=ligand_scope,
            endpoint=endpoint,
            ligand_refs=ligand_refs,
            limit=limit,
            retry=retry,
        )

    @arg_digest()
    def enrich_ligand_deck(
        self,
        *,
        plan,
        chembl_client=None,
        ccd_client=None,
        unichem_client=None,
        brenda_client=None,
        sabio_rk_client=None,
        skip_digestion=False,
    ):
        """Return an independent ligand Deck after acquiring just the reviewed records."""
        from .reading_ligands import enrich

        return enrich(
            self,
            plan,
            dict(
                chembl_client=chembl_client,
                ccd_client=ccd_client,
                unichem_client=unichem_client,
                brenda_client=brenda_client,
                sabio_rk_client=sabio_rk_client,
            ),
        )

    @arg_digest()
    def with_ligand_deck(
        self,
        ligand_deck,
        *,
        molecular_system=None,
        coordinate_source=None,
        skip_digestion=False,
    ):
        """Read the same protein questions with a new ligand Deck, keeping the packet.

        Recheck native groups on the original molecular system when present.
        The original reading remains available. No source is contacted.
        """
        from .reading_ligands import recapture

        return recapture(self, ligand_deck, molecular_system, coordinate_source)

    @property
    def ligand_changes(self):
        """Identity and site associations that changed since the last ligand update."""
        return deepcopy(self._deck.meta.get("ligand_changes"))

    @arg_digest()
    def source_assertion(self, source_citation, skip_digestion=False):
        """Follow a citation through its exact recorded Card or Tile pin."""
        from .reading_support import recover

        return recover(self._deck, self._cards_by_pin, source_citation)

    @arg_digest()
    def terms(self, use, skip_digestion=False):
        """Inspect current source terms for packet support, Cards and full statements."""
        from .reading_support import terms

        return terms(self._deck, self._cards_by_pin, self._packet, use)

    def _view_requirements(self):
        """Report missing inputs, independently of the results of a view."""
        data = self._deck.meta
        properties = self.list_properties()
        typed = [] if data["kind"] == FORMAT else ["typed capture"]
        profiles = [] if "ligand_profiles" in properties else ["ligand_profiles"]
        sequence = [] if "canonical_sequence" in properties else ["canonical_sequence"]
        assays = typed + profiles
        positions = typed + sequence
        active = positions.copy()
        if {"reported_sites", "annotated_active_sites"}.isdisjoint(properties):
            active.append("reported_sites or annotated_active_sites")
        variants = assays + sequence
        constructs = variants.copy()
        entries = {
            pin
            for pin in data["related_tiles"]
            if data["tiles"][pin]["format"] == PDB_ENTRY_FORMAT
        }
        if not entries:
            constructs.append("related_tiles with a PDB entry")
        elif len(entries) > 1:
            constructs.append("pdb_entry argument")
        paired = positions.copy()
        if data["comparison"] is None:
            paired.append("comparator")
        if data["comparison"] is None or data["comparison"]["position_pairs"] is None:
            paired.append("residue_map")
        return {
            "assays": assays,
            "plan_ligand_deck": assays.copy(),
            "assay_variants": variants,
            "assay_constructs": constructs,
            "at_positions": positions,
            "at_positions('active')": active,
            "paired_positions": paired,
        }

    def summary(self):
        """Show the packet scope, saved answers and missing inputs per view.

        An empty missing-input list describes capture prerequisites only.
        Check the answer status and source coverage before interpreting results.
        """
        data = self._deck.meta
        return {
            "packet_query": self._packet.query.to_dict(),
            "missing_inputs": self._view_requirements(),
            "roles": {role: self._packet.entities[role]["ref"] for role in self._roles},
            "role_indices": self.role_indices,
            "properties": {
                role: {
                    key: _summary(data["answers"][role][key])
                    for key in self.list_properties()
                }
                for role in self._roles
            },
            "ligand_ref": self.ligand_ref,
            "groups": None
            if data.get("groups") is None
            else [
                {
                    k: row.get(k)
                    for k in (
                        "group_index",
                        "role",
                        "molecule_index",
                        "reference_position",
                        "status",
                    )
                }
                for row in data["groups"]
            ],
            "tiles": len(data["tiles"]),
            "typed": data["kind"] == FORMAT,
        }

    def __repr__(self):
        data = self._deck.meta
        roles = ", ".join(
            self._packet.entities[role]["ref"]
            .split("@")[0]
            .removeprefix("sabueso:protein:")
            for role in self._roles
        )
        return f"ProteinReading({roles}, properties={len(self.list_properties())}, groups={len(data.get('groups') or [])}, tiles={len(data['tiles'])})"

    def _repr_html_(self):
        scope = self.summary()
        header = "".join(f"<th>{escape(role)}</th>" for role in scope["roles"])
        rows = []
        for key in self.list_properties():
            cells = []
            for properties in scope["properties"].values():
                detail = properties[key]
                count = f" ({detail['items']})" if "items" in detail else ""
                if "anchored_profiles" in detail:
                    count = f" ({detail['anchored_profiles']} of {detail['items']} with an exact key)"
                cells.append(f"<td>{escape(detail['status'])}{count}</td>")
            rows.append(f"<tr><th>{escape(key)}</th>{''.join(cells)}</tr>")
        caption = escape(repr(self))
        if scope["ligand_ref"] is not None:
            caption += f"<br>Selected form {escape(scope['ligand_ref'])}"
        return (
            f"<table><caption>{caption}</caption>"
            f"<thead><tr><th>Property</th>{header}</tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table>"
        )

    def snapshot_id(self):
        """Content address of the complete reading, independent of its storage name."""
        return self._snapshot

    @arg_digest()
    def to_jsonl(self, path, skip_digestion=False):
        """Write the complete reading to a new file. Return its logical snapshot ID."""
        from sabueso.tools.deck.storage import _save_deck_jsonl

        snapshot = self.snapshot_id()
        _save_deck_jsonl(self._deck, path, replace=False)
        return snapshot

    @arg_digest()
    def save(self, store, deck_name, skip_digestion=False):
        """Persist all input pins and results in a single Deck transaction."""
        if store is None:
            raise ArgumentError("A reading requires a KnowledgeStore.")
        return store.save_deck(self._deck, deck_name)
