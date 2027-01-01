"""Value-first queries across captured Cards, Decks and Tiles."""

from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass, replace
from difflib import get_close_matches
from inspect import signature
from numbers import Integral
from pathlib import Path

from argdigest import ArgumentConsistencyError, UnknownArgumentError

from sabueso._private.argdigest import arg_digest
from sabueso._private.argdigest.argument.card_type import digest_card_type
from sabueso._private.argdigest.argument.include_aliases import digest_include_aliases

from . import molecular_query_native as native
from .card import Card
from .compound_recognition import (
    COMPOUND_TYPES,
    NAMED_COMPOUND_TYPES,
    CapturedCompounds,
    compound_assignment,
    compound_requested,
    definition_codes,
    identity_support,
)
from .deck import Deck, validate_inventory_binding
from .errors import ArgumentError, ConnectorError, RecordNotFoundError
from .molecular_properties import PROPERTIES, PropertyAnswer, property_names
from .protein_table import ProteinTable, SiteTable
from .solubility import SOLUBILITY_FIELDS, shared_rows, solubility_conditions
from .tile import Tile

UNSET = object()
FAMILIES = {"protein": "protein", "small_molecule": "small molecule"}
NATIVE_CARD_TYPES = {name: kind for kind, name in FAMILIES.items()} | {
    "peptide": "peptide"
}


@arg_digest(digestion_source=None, strictness="ignore")
def _digest_property_flags(property_category, /, **flags):
    # The function contract handles keyword admission. The shared getter validates
    # the Boolean values for every registered property, including future entries.
    return flags


def _property_error(key, names):
    valid = ", ".join(names) or "(none)"
    hint = ""
    if key == "sequence":
        hint = ". Specify a canonical, isoform or observed sequence"
        if "canonical_sequence" in names:
            hint += ". Use canonical_sequence for the reference protein sequence"
    else:
        matches = get_close_matches(key, names, n=1, cutoff=0.75)
        if matches:
            hint = f". Suggested spelling is {matches[0]!r}"
    return ArgumentError(
        argument=key, value=key, reason=f"valid property names are {valid}{hint}"
    )


def _properties(category, names, flags):
    for reserved in ("property_category", "skip_digestion"):
        if reserved in flags:
            raise _property_error(reserved, names)
    try:
        flags = _digest_property_flags(category, **flags)
    except UnknownArgumentError as exc:
        raise _property_error(exc.context.argname, names) from None
    except ArgumentConsistencyError:
        raise ArgumentError(
            argument="properties",
            value=tuple(flags),
            reason="supply only one spelling for each property",
        ) from None
    for key, value in flags.items():
        if key not in names:
            raise _property_error(key, names)
        if type(value) is not bool:
            raise ArgumentError("Expected a Boolean property flag.", argument=key)
    keys = tuple(name for name in names if flags.get(name))
    if not keys:
        raise ArgumentError("Request at least one scientific property.")
    return keys


def _conditions(keys, solvent, temperature, ph, assay_species):
    """Route each condition to just the properties it qualifies."""
    from sabueso._private.argdigest.argument.assay_species import digest_assay_species
    from sabueso._private.argdigest.argument.ph import digest_ph

    solubility = solubility_conditions(keys, solvent, temperature)
    filters = dict.fromkeys(SOLUBILITY_FIELDS.intersection(keys), solubility)
    if ph is not None:
        if "logd" not in keys:
            raise ArgumentError("A pH filter requires logd.", argument="ph")
        filters["logd"] = digest_ph(ph)
    if assay_species is not None:
        if "microsomal_clearance" not in keys:
            raise ArgumentError(
                "An assay species filter requires microsomal_clearance.",
                argument="assay_species",
            )
        filters["microsomal_clearance"] = digest_assay_species(assay_species)
    return filters


def _query_kind(query_input, card_type, family, category):
    if category == "tiles" and (card_type is not None or family is not None):
        raise ArgumentError("A Tile query takes Tile properties on its own subject.")
    if family is not None and card_type not in (None, family):
        raise ArgumentError("Incompatible family and Card scope.", argument="card_type")
    if isinstance(query_input, Card):
        kind = query_input.meta.get("entity_type") or ""
        if (family or card_type) not in (None, kind):
            raise ArgumentError(
                argument="card_type",
                value=family or card_type,
                reason=f"the supplied Card has type {kind!r}",
            )
        return kind
    if isinstance(query_input, Tile):
        return query_input.kind
    return family or card_type


@arg_digest()
def _query_options(output="value", return_indices=False, skip_digestion=False):
    # Preserve the same checks when digestion is explicitly skipped.
    if output not in ("value", "source", "both"):
        raise ArgumentError("Expected value, source or both.", argument="output")
    if type(return_indices) is not bool:
        raise ArgumentError("Expected a Boolean.", argument="return_indices")
    return output, return_indices


@arg_digest()
def _query_assignments(entity_assignments, skip_digestion=False):
    from sabueso._private.argdigest.argument.entity_assignments import (
        digest_entity_assignments,
    )

    return digest_entity_assignments(entity_assignments)


def _selection(selection):
    if isinstance(selection, str):
        return selection
    if hasattr(selection, "ndim") and selection.ndim != 1:
        raise ArgumentError("Expected a flat molecule selection.", argument="selection")
    if isinstance(selection, (tuple, list)) or hasattr(selection, "ndim"):
        if all(isinstance(i, Integral) and not isinstance(i, bool) for i in selection):
            return [int(i) for i in selection]
    raise ArgumentError(
        "Expected a selection expression or flat indices.", argument="selection"
    )


@dataclass(frozen=True)
class Subject:
    value: Card | Tile
    ref: str
    kind: str
    position: int
    occurrence: dict | None = None

    @property
    def identifier(self):
        card_id = self.value.id
        return card_id.split(":", 2)[2] if card_id and card_id.count(":") >= 2 else None

    @property
    def identifiers(self):
        identifier = self.identifier
        own_identity = self.value.entity_identities.get(identifier, {})
        return {identifier, *own_identity.get("records", ())}


def _subjects(values, *, inventory=None, detach):
    copies = {}
    subjects = []
    for i, value in enumerate(values):
        if isinstance(value, Card):
            if id(value) not in copies:
                card = value._detached_copy() if detach else value
                ref = card.pinned_ref() if card.id else card.snapshot_id()
                copies[id(value)] = (card, ref)
            card, ref = copies[id(value)]
            occurrence = None
            if inventory is not None:
                position = inventory["member_occurrences"][i]
                if position is not None:
                    occurrence = deepcopy(inventory["rows"][position])
            subjects.append(
                Subject(card, ref, card.meta.get("entity_type"), i, occurrence)
            )
        elif isinstance(value, Tile):
            subjects.append(Subject(value, value.pinned_ref(), value.kind, i))
        else:
            raise ArgumentError("Expected captured Cards or Tiles.")
    return subjects


def _collection(value, expected, argument):
    if not isinstance(value, (list, tuple)) or not all(
        isinstance(x, expected) for x in value
    ):
        raise ArgumentError(
            f"Expected a collection of {expected.__name__} objects.", argument=argument
        )
    return value


def _matches_identifier(identifier, subject):
    if not isinstance(identifier, str):
        return False
    namespace, _, accession = identifier.strip().partition(":")
    normalized = (
        f"{namespace.lower()}:{accession}" if accession else f"uniprot:{namespace}"
    )
    if primary := native.primary_accession(identifier):
        normalized = f"uniprot:{primary}"
    if normalized.startswith(("pubchem:", "pdb.ligand:")):
        return subject.kind == "small_molecule" and bool(
            identity_support(normalized, subject.value)
        )
    return normalized in subject.identifiers


def _matching_subjects(identifier, subjects):
    return [subject for subject in subjects if _matches_identifier(identifier, subject)]


def _native_candidates(subjects, kind, assignment, coordinate, observed, resolved):
    """Intersect independent identity claims, keeping both sides of a conflict."""
    if coordinate and not coordinate.get("identifier"):
        coordinate = None
    if not assignment and not coordinate:
        return observed, None
    if coordinate or kind in ("protein", "peptide"):
        accession, problem = native.protein_assignment(assignment, coordinate)
        if accession:
            # Equivalent spellings of a primary accession are one criterion.
            criteria = [_matching_subjects(f"uniprot:{accession}", subjects)]
        elif problem == "conflicting_assignments":
            criteria = [
                _matching_subjects(b["identifier"], subjects)
                for b in (assignment, coordinate)
            ]
        else:
            if coordinate:
                return [], problem or "unsupported_protein_assignment"
            # RefSeq and supplied proteins can be named by an exact captured
            # identifier. They cannot replace an independent coordinate claim.
            exact = [
                s
                for s in subjects
                if s.kind == "protein" and s.identifier == assignment["identifier"]
            ]
            if not exact:
                return [], problem
            criteria = [exact]
    else:
        _, _, problem = compound_assignment(assignment, captured=True)
        if problem:
            return [], problem
        criteria = [_matching_subjects(assignment["identifier"], subjects)]
    if resolved:
        criteria.append(resolved)
    candidates = [s for s in criteria[0] if all(s in group for group in criteria[1:])]
    if problem == "conflicting_assignments" or (len(criteria) > 1 and not candidates):
        union = {s.position: s for group in criteria for s in group}
        return list(union.values()), "conflicting_assignments"
    return candidates, None


def _choose(candidates):
    if not candidates:
        return None, "no_eligible_card"
    if len({s.ref for s in candidates}) > 1:
        return None, "ambiguous"
    return candidates[0], "matched"


def _local_compound_gap(subject, index):
    """Explain a local entity without claiming another copy's chemical gap."""
    resolution = subject.occurrence["resolution"]
    checks = resolution.get("chemical_checks", ())
    check = next((c for c in checks if c["molecule_index"] == index), {})
    reason = resolution.get("reason")
    if check and not check.get("reason") and any(c.get("reason") for c in checks):
        reason = "other_copy_unverified"
    return {
        "inventory_reason": resolution.get("reason"),
        "reason": check.get("reason", reason),
        "chemical_check": check.get("chemical_check"),
        "recognition_rule": check.get("recognition_rule"),
        "recognition_basis": check.get("recognition_basis", "unresolved"),
    }


class MolecularQuery:
    """Evaluate several properties against the same captured inputs."""

    def __init__(
        self,
        query_input=UNSET,
        *,
        cards=UNSET,
        tiles=UNSET,
        molecular_system=None,
        selection=UNSET,
        card_type=None,
        entity_assignments=None,
        coordinate_source=None,
        source_policy="captured",
        rcsb_client=None,
        bigsoldb_client=None,
        partition_client=None,
        sampl7_client=None,
        openadmet_client=None,
        ligand_deck=None,
        ligand=None,
        target_deck=None,
        chembl_client=None,
        skip_digestion=False,
        _detach=True,
        _capture_groups=True,
    ):
        if query_input is not UNSET and (cards is not UNSET or tiles is not UNSET):
            raise ArgumentError("Supply a subject or explicit collections.")
        if query_input is UNSET and cards is UNSET and tiles is UNSET:
            raise ArgumentError("Supply a Deck, Card, Tile or explicit collections.")
        card_type = digest_card_type(card_type)
        if source_policy not in ("captured", "acquire_missing"):
            raise ArgumentError("Unknown source policy.", argument="source_policy")
        if rcsb_client is not None and source_policy != "acquire_missing":
            raise ArgumentError(
                "An acquisition client requires acquire_missing.",
                argument="rcsb_client",
            )
        self._skip = skip_digestion
        self._policy = source_policy
        self._rcsb_client = rcsb_client
        from sabueso._private.argdigest.argument.bigsoldb_client import (
            digest_bigsoldb_client,
        )
        from sabueso._private.argdigest.argument.openadmet_client import (
            digest_openadmet_client,
        )
        from sabueso._private.argdigest.argument.partition_client import (
            digest_partition_client,
        )
        from sabueso._private.argdigest.argument.sampl7_client import (
            digest_sampl7_client,
        )

        from .compound_tables import shared_readings

        self._bigsoldb_client = shared_rows(digest_bigsoldb_client(bigsoldb_client))
        self._tables = shared_readings(
            partition_client=digest_partition_client(partition_client),
            sampl7_client=digest_sampl7_client(sampl7_client),
            openadmet_client=digest_openadmet_client(openadmet_client),
        )
        from .effect_properties import EffectReadings
        from .ligand_selection import prepare

        self._ligand, ligand_deck = prepare(ligand, ligand_deck)
        from sabueso._private.argdigest.argument.chembl_client import (
            digest_chembl_client,
        )
        from sabueso._private.argdigest.argument.target_deck import digest_target_deck

        if chembl_client is not None and source_policy != "acquire_missing":
            raise ArgumentError(
                argument="chembl_client", reason="use source_policy='acquire_missing'"
            )
        if target_deck is not None and source_policy != "captured":
            raise ArgumentError(
                argument="target_deck",
                reason="a target Deck is a captured search scope",
            )
        targets = digest_target_deck(target_deck)
        from .tested_targets import ChEMBLSearch

        self._target_lookup = (
            ChEMBLSearch(digest_chembl_client(chembl_client))
            if source_policy == "acquire_missing"
            else (
                Deck(
                    [c._detached_copy() for c in targets.cards], deepcopy(targets.meta)
                )
                if targets is not None and _detach
                else targets
            )
        )
        self._ligand_selections = {}
        self._effect_readings = EffectReadings(ligand_deck, detach=_detach)
        self._source_cache = {}
        self._properties = {}
        self._capture_support = _detach
        self._scope = None
        self._bindings = {}
        self._observed_sequences = {}
        self._sequence_candidates = {}
        self._card_type = card_type
        self._scalar = (
            isinstance(query_input, (Card, Tile)) and molecular_system is None
        )
        self._tile_axis = isinstance(query_input, Tile) or (
            query_input is UNSET and cards is UNSET
        )
        self._category = "tiles" if self._tile_axis else "cards"
        self._kind = _query_kind(query_input, card_type, None, self._category)
        if self._tile_axis and molecular_system is not None:
            raise ArgumentError(
                "A Tile query takes Tile properties on its own subject."
            )
        if molecular_system is None and (
            selection is not UNSET
            or entity_assignments is not None
            or coordinate_source is not None
        ):
            raise ArgumentError(
                "A native selection or binding requires a molecular system."
            )
        retained = []
        inventory = None
        if isinstance(query_input, Deck):
            values = query_input.cards
            inventory = query_input.meta.get("entity_inventory")
            if coordinate_source is not None or (
                molecular_system is not None
                and query_input._coordinate_reference is not None
            ):
                retained = [
                    Tile.from_dict(t)
                    for t in query_input.meta.get("tiles", {}).values()
                ]
        elif isinstance(query_input, (Card, Tile)):
            values = [query_input]
        elif query_input is UNSET:
            retained = _collection(tiles, Tile, "tiles") if tiles is not UNSET else []
            values = retained if self._tile_axis else _collection(cards, Card, "cards")
        else:
            raise ArgumentError(
                "Expected a Deck, Card or Tile.", argument="query_input"
            )

        self._subjects = _subjects(values, inventory=inventory, detach=_detach)
        if inventory is not None:
            validate_inventory_binding(
                query_input.meta, [s.ref for s in self._subjects]
            )
        if molecular_system is not None:
            self._bind(
                query_input,
                molecular_system,
                _selection("all" if selection is UNSET else selection),
                entity_assignments,
                coordinate_source,
                retained,
                _capture_groups,
            )

    def _bind(
        self,
        query_input,
        system,
        selection,
        assignments,
        coordinate_source,
        tiles,
        capture_groups,
    ):
        assignments = _query_assignments(assignments, skip_digestion=self._skip) or {}
        compounds = CapturedCompounds(self._subjects)
        scope = self._scope = native.NativeScope(
            system,
            selection,
            capture_groups=capture_groups,
            assigned_entities=assignments,
            definitions=definition_codes(s.value for s in compounds.compounds),
            ligand_deck=self._effect_readings.deck,
        )
        if set(assignments) - set(range(scope.n_entities)):
            raise ArgumentError(
                "An assignment refers to an entity outside the input.",
                argument="entity_assignments",
            )
        current = getattr(query_input, "_native_query_input", None)
        native_members = defaultdict(list)
        stale = False
        if current is not None and current[0]() is system:
            signature = native.topology_signature(scope.msm, system, scope.topology)
            stale = current[1] != signature
            if not stale:
                for subject in self._subjects:
                    if subject.occurrence is not None:
                        for molecule in subject.occurrence["molecule_instances"]:
                            native_members[molecule["index"]].append(subject)
        if coordinate_source is not None and not isinstance(
            coordinate_source, (str, Path)
        ):
            raise ArgumentError(
                "Expected the local coordinate file path.", argument="coordinate_source"
            )

        def card_for(accession):
            subject, _ = _choose(
                [
                    s
                    for s in self._subjects
                    if s.kind == "protein" and s.identifier == f"uniprot:{accession}"
                ]
            )
            return subject.value if subject else None

        coords, reason = ({}, None)
        check_components = bool(compounds.compounds) and any(
            scope.check_component(i) for i in scope.indices
        )
        if coordinate_source is not None:
            check, source = native.coordinate_bindings, coordinate_source
        else:
            check = native.captured_coordinate_bindings
            # Keep the independent coordinate check for each copy, including
            # entities with explicit assignments that may contradict it.
            source = getattr(query_input, "_coordinate_reference", None)
            if source is None:
                reason = getattr(query_input, "_coordinate_reference_status", None)
        if (
            source is not None
            and scope.indices
            and (
                coordinate_source is not None
                or check_components
                or any(scope.types[i] == "protein" for i in scope.indices)
            )
        ):
            try:
                coords, reason = check(
                    scope,
                    system,
                    source,
                    tiles,
                    capture_groups=capture_groups,
                    card_for=card_for,
                    include_components=check_components,
                )
            except (OSError, EOFError, KeyError, TypeError, ValueError) as exc:
                coords, reason = (
                    {},
                    f"coordinate_input_unavailable: {type(exc).__name__}",
                )

        protein_cards = any(subject.kind == "protein" for subject in self._subjects)
        for i in dict.fromkeys(scope.indices):
            assignment = assignments.get(scope.entities[i])
            coord = coords.get(i)
            component = None
            if coord and "component_id" in coord:
                component, coord = coord, None
            observed = native_members.get(i, [])
            resolved_native = [
                s
                for s in observed
                if s.occurrence["resolution"]["status"] == "resolved"
            ]
            candidates, problem = _native_candidates(
                self._subjects,
                scope.types[i],
                assignment,
                coord,
                observed,
                resolved_native,
            )
            conflicting = problem == "conflicting_assignments"
            chemistry = {}
            retained_assignment = (
                resolved_native[0].occurrence["resolution"].get("assignment")
                if resolved_native
                else None
            )
            check_copy = compound_requested(
                scope.types[i], assignment or retained_assignment, component
            )
            if (
                check_copy
                and not problem
                and not stale
                and not coord
                and (not observed or resolved_native or assignment)
            ):
                candidates, chemistry = compounds.resolve(
                    scope,
                    system,
                    i,
                    candidates,
                    assignment=assignment or retained_assignment,
                    retained=bool(resolved_native),
                    declaration=component,
                )
                if retained_assignment and assignment is None:
                    assignment = retained_assignment
                conflicting = chemistry.get("reason") == "conflicting_assignments"
            kind = NATIVE_CARD_TYPES.get(scope.types[i], "molecular_entity")
            if check_copy and scope.types[i] in NAMED_COMPOUND_TYPES:
                kind = "small_molecule"
            if (
                scope.types[i] in ("unknown", None)
                and candidates
                and all(s.kind == "small_molecule" for s in candidates)
            ):
                kind = "small_molecule"
            if (
                protein_cards
                and scope.types[i] == "protein"
                and not candidates
                and assignment is None
                and coord is None
            ):
                self._observed_sequences[i], _ = native.protein_observation(
                    scope, system, i
                )
            self._bindings[i] = (
                candidates,
                {
                    "molecule_index": i,
                    "entity_index": scope.entities[i],
                    "molecule_type": scope.types[i],
                    "card_type": kind,
                    "assignment": assignment,
                    "coordinate": coord,
                    "coordinate_status": reason,
                    "reason": "conflicting_assignments"
                    if conflicting
                    else "stale_topology"
                    if stale
                    else problem,
                    "same_native_input": bool(observed),
                    "native_occurrences": tuple(
                        {
                            "entity_index": s.occurrence["occurrence"],
                            "card_ref": s.ref,
                            "status": s.occurrence["resolution"]["status"],
                            "assignment": s.occurrence["resolution"].get("assignment"),
                        }
                        for s in observed
                    ),
                    "conflicting_assignments": conflicting,
                    **chemistry,
                },
            )

    def get(
        self,
        *,
        output="value",
        return_indices=False,
        solvent=None,
        temperature=None,
        ph=None,
        assay_species=None,
        **flags,
    ):
        """Get named properties, optionally with their supporting citations.

        Each property is requested with a Boolean flag. One flag returns one
        property, and several return a dictionary of aligned columns. Choose
        the source output for citations or both for detailed answers. With a
        native system, return_indices provides the indices beside the payload.
        For either solubility property, supply an optional solvent name or
        a temperature with units (one value or an inclusive pair of bounds).
        For logd, ph accepts one value or an inclusive pair of bounds.
        For microsomal_clearance, assay_species accepts human, rat or mouse.
        """
        keys = _properties(self._category, self.list_properties(), flags)
        return self._evaluate(
            None,
            output,
            return_indices,
            keys,
            _conditions(keys, solvent, temperature, ph, assay_species),
        )

    @arg_digest()
    def describe_property(self, property_name):
        """Describe a getter in the scope of this bound query."""
        from .property_catalog import describe

        return describe(property_name, self._category, self._kind)

    def list_properties(self, *, include_aliases=False):
        """Return the property names admitted by this bound query."""
        return property_names(
            self._category,
            self._kind,
            include_aliases=digest_include_aliases(include_aliases),
        )

    @property
    def proteins(self):
        """Queries scoped to proteins."""
        return ProteinQueries(self)

    @property
    def small_molecules(self):
        """Queries scoped to small molecules."""
        return SmallMoleculeQueries(self)

    def _evaluate(self, family, output, return_indices, keys, filters):
        from .ligand_selection import check

        check(keys, self._ligand)
        output, return_indices = _query_options(
            output, return_indices, skip_digestion=self._skip
        )
        if return_indices and self._scope is None:
            raise ArgumentError(
                "Returning molecule indices requires a molecular system.",
                argument="return_indices",
            )
        if family is not None and (
            self._tile_axis or self._card_type not in (None, family)
        ):
            raise ArgumentError(
                "Incompatible family and Card scope.", argument="card_type"
            )
        if self._scope is not None:
            indices = [
                i
                for i in self._scope.indices
                if family is None or self._bindings[i][1]["card_type"] == family
            ]
            rows = [self._native_row(i, family, output) for i in indices]
        else:
            wanted = family or self._card_type
            rows = [
                (s, None, None, (s.position,))
                for s in self._subjects
                if wanted is None or wanted == s.kind
            ]
        result = {}
        for key in keys:
            criteria = filters.get(key)
            column = [self._cell(key, row, output, criteria) for row in rows]
            result[key] = column[0] if self._scalar else column
        payload = result[keys[0]] if len(keys) == 1 else result
        return (indices, payload) if return_indices else payload

    def _native_row(self, index, family, output):
        candidates, binding = self._bindings[index]
        wanted = family or self._card_type
        eligible = [s for s in candidates if wanted is None or s.kind == wanted]
        subject, status = _choose(eligible)
        if binding["conflicting_assignments"]:
            subject, status = None, "ambiguous"
        elif not candidates and (
            binding["reason"] or not (binding["assignment"] or binding["coordinate"])
        ):
            status = "unassigned"
        binding = {
            **binding,
            "status": status,
            "candidate_refs": tuple(dict.fromkeys(s.ref for s in candidates)),
        }
        if (
            subject is not None
            and subject.kind == "small_molecule"
            and binding["assignment"] is not None
        ):
            support = identity_support(
                binding["assignment"]["identifier"], subject.value
            )
            if support:
                binding["assignment_source_assertion_ids"] = support
        if (
            status == "unassigned"
            and output == "both"
            and self._scope.types[index] == "protein"
        ):
            hits = self._protein_candidates(index)
            if hits:
                binding["sequence_candidates"] = hits
                binding["candidate_reason"] = "sequence_only"
        return subject, binding, status, tuple(s.position for s in eligible)

    def _protein_candidates(self, index):
        if index not in self._sequence_candidates:
            observed = self._observed_sequences.get(index)
            hits = {}
            if observed:
                for subject in self._subjects:
                    if subject.kind != "protein" or subject.ref in hits:
                        continue
                    answer = self._read("canonical_sequence", subject, True)
                    if answer.status == "known" and observed in answer.value:
                        hits[subject.ref] = {
                            "card_ref": subject.ref,
                            "identifier": subject.identifier,
                            "rule": "native_exact_sequence_candidate@1",
                            "observed_length": len(observed),
                            "canonical_length": len(answer.value),
                            "source_assertion_ids": [
                                s.assertion_id for s in answer.sources
                            ],
                        }
            self._sequence_candidates[index] = list(hits.values())
        return self._sequence_candidates[index]

    def _read(self, key, subject, cite, filters=None):
        from .ligand_selection import PROPERTIES as FILTERABLE

        definition = PROPERTIES[key]
        reader = definition.reader
        cite = cite or self._capture_support
        cache_key = (key, subject.ref, cite, filters)
        if cache_key not in self._properties:
            if subject.kind not in definition.types_for(self._category):
                answer = PropertyAnswer(status="not_applicable")
            else:
                options = {}
                if key in self._tables:
                    options["client"] = self._tables[key]
                elif definition.client_option is not None:
                    options["client"] = getattr(self, f"_{definition.client_option}")
                if filters is not None:
                    options["conditions"] = filters
                answer = reader(subject.value, subject.ref, cite=cite, **options)
            if (
                definition.acquire_pdb_entry
                and answer.status == "unknown_coverage"
                and self._policy == "acquire_missing"
            ):
                answer = self._acquire_pdb_entry(subject, reader, cite)
            if (
                self._ligand is not None
                and subject.kind == "protein"
                and key in FILTERABLE
            ):
                from .ligand_selection import LigandSelection

                if subject.ref not in self._ligand_selections:
                    self._ligand_selections[subject.ref] = LigandSelection(
                        subject.value, self._effect_readings.deck, self._ligand
                    )
                answer = self._ligand_selections[subject.ref].select(key, answer)
            if cite and answer.coverage and subject.kind == "protein":
                from .property_explanation import request_gaps

                gaps = request_gaps(subject.value, answer.coverage)
                if gaps:
                    answer = replace(answer, request_gaps=gaps)
            self._properties[cache_key] = answer
        return self._properties[cache_key]

    def _acquire_pdb_entry(self, subject, reader, cite):
        from sabueso.tools.db import rcsb
        from sabueso.tools.tile import pdb_tile

        if subject.ref not in self._source_cache:
            try:
                entry = rcsb.explore_entry(
                    subject.value.subject_ref,
                    scope="deposited",
                    client=self._rcsb_client,
                )
                new_tile = pdb_tile(entry)
                extent = entry.coverage
                reason = None
            except (ConnectorError, RecordNotFoundError) as exc:
                new_tile, extent, reason = None, None, str(exc)
            self._source_cache[subject.ref] = (new_tile, extent, reason)
        tile, extent, reason = self._source_cache[subject.ref]
        if tile is None:
            return PropertyAnswer(
                status="unavailable",
                coverage=[{"source": "RCSB PDB", "reason": reason}],
            )
        pin = tile.pinned_ref()
        answer = reader(tile, pin, cite=cite)
        return replace(
            answer,
            coverage=[{"source": "RCSB PDB", "tile_ref": pin, "coverage": extent}],
        )

    def _cell(self, key, row, output, filters):
        subject, binding, status, members = row
        definition = PROPERTIES[key]
        if (
            binding is not None
            and subject is not None
            and subject.occurrence is not None
            and subject.occurrence["resolution"]["status"] == "local"
            and binding["assignment"] is None
            and binding["coordinate"] is None
            and str(subject.value.id).split(":", 2)[-1].startswith("local:")
            and not (definition.local_capture and binding["same_native_input"])
        ):
            if (
                binding["molecule_type"] in COMPOUND_TYPES
                and binding["same_native_input"]
            ):
                binding = {
                    **binding,
                    **_local_compound_gap(subject, binding["molecule_index"]),
                }
            subject, status = None, "unassigned"
            binding = {**binding, "status": status}
        if (
            binding is not None
            and binding["card_type"] not in definition.card_types
            and not (
                binding["molecule_type"] in ("unknown", None)
                and subject is None
                and "small_molecule" in definition.card_types
            )
        ):
            answer = PropertyAnswer(status="not_applicable")
        elif subject is None:
            answer = PropertyAnswer(
                status=status, reason=binding.get("reason") if binding else None
            )
        else:
            answer = self._read(key, subject, output != "value", filters)
        placed = (
            definition.positional
            and binding is not None
            and bool(answer.value)
            and (
                output != "source"
                or (definition.places_ligands and self._scope.ligands is not None)
            )
        )
        if placed:
            canonical = (
                self._read("canonical_sequence", subject, False).value
                if binding["coordinate"] is not None
                else None
            )
            answer = native.place_property(
                key,
                answer,
                binding,
                self._scope,
                canonical,
                card=subject.value,
            )
        if output == "source":
            return deepcopy(answer.sources)
        if output == "value":
            return answer.value if placed else deepcopy(answer.value)
        if subject is not None and subject.kind == "small_molecule":
            from .molecule_guidance import capture

            answer = capture(subject, key, answer, filters, self._source_cache)
        if binding is not None and binding["coordinate"] is not None:
            binding = {
                **binding,
                "coordinate": native.coordinate_summary(binding["coordinate"]),
            }
        if answer.binding:
            binding = {**answer.binding, **(binding or {})}
        return replace(
            deepcopy(answer),
            property_name=key,
            binding=deepcopy(binding),
            subject_ref=subject.ref if subject else None,
            member_indices=members,
        )


class _FamilyQueries:
    family: str

    def __init__(self, parent):
        self._parent = parent

    @arg_digest()
    def describe_property(self, property_name):
        """Describe a getter admitted by this molecular family."""
        from .property_catalog import describe

        self.list_properties()
        return describe(property_name, "cards", self.family)

    def list_properties(self, *, include_aliases=False):
        """Return the property names for this molecular family."""
        if (
            isinstance(self._parent, Card)
            and self._parent.meta.get("entity_type") != self.family
        ):
            raise ArgumentError(
                "Incompatible family and Card scope.", argument="card_type"
            )
        if isinstance(self._parent, MolecularQuery) and (
            self._parent._tile_axis or self._parent._kind not in (None, self.family)
        ):
            raise ArgumentError(
                "Incompatible family and Card scope.", argument="card_type"
            )
        return property_names(
            "cards",
            self.family,
            include_aliases=digest_include_aliases(include_aliases),
        )

    def _get(self, key, options):
        names = self.list_properties()
        if key not in names:
            raise _property_error(key, names)
        if isinstance(self._parent, MolecularQuery):
            output = options.pop("output", "value")
            return_indices = options.pop("return_indices", False)
            filters = _conditions(
                (key,),
                options.pop("solvent", None),
                options.pop("temperature", None),
                options.pop("ph", None),
                options.pop("assay_species", None),
            )
            if options:
                allowed = "output and return_indices"
                if key in SOLUBILITY_FIELDS:
                    allowed = "output, return_indices, solvent and temperature"
                elif key == "logd":
                    allowed = "output, return_indices and ph"
                elif key == "microsomal_clearance":
                    allowed = "output, return_indices and assay_species"
                raise ArgumentError(
                    argument=next(iter(options)),
                    reason=f"a bound property shortcut accepts {allowed}",
                )
            return self._parent._evaluate(
                self.family, output, return_indices, (key,), filters
            )
        unknown = next((name for name in options if name not in _GET_OPTIONS), None)
        if unknown is not None:
            raise ArgumentError(
                argument=unknown,
                reason="a property shortcut accepts only query options",
            )
        return get(self._parent, _family=self.family, **options, **{key: True})


class ProteinQueries(_FamilyQueries):
    """Discoverable protein properties on a Card, Deck or bound query."""

    family = "protein"

    def _region_query(self, options):
        if not isinstance(self._parent, MolecularQuery):
            return MolecularQuery(self._parent, **options)
        if options:
            raise ArgumentError(
                "Supply the molecular system and options when binding the query."
            )
        return self._parent

    def at_groups(self, group_indices, **options):
        """Locate reported protein observations for each selected local group."""
        from .protein_regions import at_groups

        return at_groups(self._region_query(options), group_indices)

    def at_positions(self, positions, **options):
        """Read one-based UniProt positions on each protein or selected native copy.

        Pass an integer, an ordered list, or "active" for annotated active sites.
        Each row keeps the residue, original observations and citations. Only
        rows with status "placed" supply a local MolSysMT group index.
        """
        from sabueso._private.argdigest.argument.positions import digest_positions

        from .protein_positions import at_positions

        selected = digest_positions(positions)
        return at_positions(self._region_query(options), selected)

    def canonical_sequences(self, **options):
        """Read the complete canonical sequence for each selected protein."""
        return self._get("canonical_sequence", options)

    canonical_sequence = canonical_sequences

    def annotated_binding_sites(self, **options):
        """Read source annotations and any verified copy-specific placements."""
        return self._get("annotated_binding_sites", options)

    def annotated_active_sites(self, **options):
        """Read source-annotated active residues with their stated roles."""
        return self._get("annotated_active_sites", options)

    def q_biolip_sites(self, **options):
        """Read Q-BioLiP assembly sites with their provider relevance flags."""
        return self._get("q_biolip_sites", options)

    def road_sites(self, **options):
        """Read ROAD binding and functional residues in the provider's PDB numbering."""
        return self._get("road_sites", options)

    def reaction_participants(self, **options):
        """Read retained Rhea side memberships for explicit UniProt references."""
        return self._get("reaction_participants", options)

    def reaction_ligand_links(self, **options):
        """Read the sites and measurements linked to each reaction participant."""
        return self._get("reaction_ligand_links", options)

    def enzyme_kinetics(self, **options):
        """Read the retained SABIO-RK experiments with construct and condition scope."""
        return self._get("enzyme_kinetics", options)

    def catalytic_activity(self, **options):
        """Read catalytic reactions and their EC and Rhea identifiers."""
        return self._get("catalytic_activity", options)

    def ligand_effects(self, **options):
        """Read declared actions with their measurements, context and ligand sites."""
        return self._get("ligand_effects", options)

    def inhibitors(self, **options):
        """Read explicit inhibitor declarations and their source-specific references."""
        return self._get("inhibitors", options)

    def activators(self, **options):
        """Read explicit activator declarations and their source-specific references."""
        return self._get("activators", options)

    def binding_sites(self, **options):
        """Read each binding annotation, aggregate and individual instance separately."""
        return self._get("binding_sites", options)

    def reported_ligands(self, **options):
        """Read ligand records with their sites and measurements by tested form."""
        return self._get("reported_ligands", options)

    def reported_sites(self, **options):
        """Read individual binding, active and family site observations."""
        return self._get("reported_sites", options)

    def site_table(
        self, *, site=None, position=None, ligand_ref=None, **options
    ) -> SiteTable:
        """Select sites and use rows.placements() to locate residues by molecule."""
        from .site_table import protein_table

        return protein_table(self, site, position, ligand_ref, options)

    def ligand_profiles(self, **options):
        """Read sites, assays, roles and gaps together for each supported ligand."""
        return self._get("ligand_profiles", options)

    def ligand_profile_table(
        self,
        *,
        ligand_ref=None,
        endpoint=None,
        construct=None,
        composition=None,
        site=None,
        category=None,
        **options,
    ) -> ProteinTable:
        """Tabulate each source observation once across selected protein copies."""
        from .ligand_profile_table import protein_table

        return protein_table(
            self,
            options,
            ligand_ref=ligand_ref,
            endpoint=endpoint,
            construct=construct,
            composition=composition,
            site=site,
            category=category,
        )

    def ligand_site_links(self, **options):
        """Compare each tested chemical record with independently reported sites."""
        return self._get("ligand_site_links", options)

    def plan_ligand_deck(self, *, endpoint=None, ligand_refs=None, **options):
        """Preview the missing records per protein capture without fetching ligands."""
        from .ligand_plan import protein_plan

        return protein_plan(self, endpoint, ligand_refs, options)

    def ligand_table(
        self, *, endpoint=None, site=None, presence=None, **options
    ) -> ProteinTable:
        """Tabulate ligand_site_links once per source measurement across selected copies."""
        from .ligand_table import protein_table

        return protein_table(self, endpoint, site, presence, options)

    def ligand_measurements(self, **options):
        """Read all retained direct-target ligand measurements."""
        return self._get("ligand_measurements", options)

    def binding_affinities(self, **options):
        """Read dissociation and inhibition constants as separate endpoints."""
        return self._get("binding_affinities", options)

    def mutation_effects(self, **options):
        """Read conditional, null and other reported effects on the original changes."""
        return self._get("mutation_effects", options)

    def site_mutations(self, **options):
        """Read reported changes and sites sharing canonical positions."""
        return self._get("site_mutations", options)

    def mutation_table(
        self, *, site=None, effect=None, position=None, **options
    ) -> ProteinTable:
        """Tabulate changes once across selected copies by site and description topic."""
        from .mutation_table import protein_table

        return protein_table(self, site, effect, position, options)

    def interface_mutations(self, **options):
        """Read the reported mutant and reference values for each binding experiment."""
        return self._get("interface_mutations", options)

    def kinetic_participants(self, **options):
        """Read parameters and their participant assignments per kinetic experiment."""
        return self._get("kinetic_participants", options)

    def variant_references(self, **options):
        """Read exact ClinVar variant names and their UniProt feature links."""
        return self._get("variant_references", options)

    def site_effects(self, **options):
        """Read deposited sites with primary citations and explicit effect claims."""
        return self._get("site_effects", options)

    def catalytic_comparisons(self, **options):
        """Read explicit literature comparisons of retained kinetic measurements."""
        return self._get("catalytic_comparisons", options)

    def enzyme_activity(self, **options):
        """Read reported regulation, roles, activity mentions and kinetic contexts."""
        return self._get("enzyme_activity", options)

    def enzyme_activity_table(self, *, category=None, **options) -> ProteinTable:
        """Read individual statements and measurements across selected copies."""
        from .enzyme_activity_table import protein_table

        return protein_table(self, category, options)

    def functional_effects(self, **options):
        """Read the full functional report for each protein."""
        return self._get("functional_effects", options)

    def regulatory_relations(self, **options):
        """Read both sides and native context of retained SIGNOR relations."""
        return self._get("regulatory_relations", options)

    def activity_regulators(self, **options):
        """Read incoming SIGNOR activity changes in the protein's taxon."""
        return self._get("activity_regulators", options)

    def activity_regulation(self, **options):
        """Read statements about activity regulation with their molecule scope."""
        return self._get("activity_regulation", options)

    def enzyme_modulators(self, **options):
        """Read retained BRENDA inhibitor and activator records per protein."""
        return self._get("enzyme_modulators", options)

    def sequence_changes(self, **options):
        """Read retained natural variants and experimental mutagenesis."""
        return self._get("sequence_changes", options)

    def oligomeric_state(self, **options):
        """Read the protein's source-declared subunit organization."""
        return self._get("oligomeric_state", options)

    def biological_assemblies(self, **options):
        """Read the retained assemblies by PDB entry."""
        return self._get("biological_assemblies", options)

    def deposited_ligand_measurements(self, **options):
        """Read the measurements relayed for each PDB entry and ligand component."""
        return self._get("deposited_ligand_measurements", options)

    def interfaces(self, **options):
        """Read the source-declared partner and residue records."""
        return self._get("interfaces", options)


class SmallMoleculeQueries(_FamilyQueries):
    """Discoverable small-molecule properties on a Deck or a bound query."""

    family = "small_molecule"

    def tested_targets(self, **options):
        """Read tested targets from a protein Deck or a requested ChEMBL lookup."""
        return self._get("tested_targets", options)

    def inchikey(self, **options):
        """Read the reported InChIKey of each compound."""
        return self._get("inchikey", options)

    def inchi(self, **options):
        """Read the reported InChI representation of each compound."""
        return self._get("inchi", options)

    def molecular_formula(self, **options):
        """Read each reported molecular formula."""
        return self._get("molecular_formula", options)

    def molecular_weight(self, **options):
        """Read the reported molecular weight of each compound as a quantity."""
        return self._get("molecular_weight", options)

    def solubility(self, **options):
        """Read the separate measurements and conditions for each compound."""
        return self._get("solubility", options)

    def logd(self, **options):
        """Read experimental n-octanol/water logD, optionally filtered by pH."""
        return self._get("logd", options)

    def partition_coefficients(self, **options):
        """Read the reported logPN and logPI values with separate support."""
        return self._get("partition_coefficients", options)

    def pka(self, **options):
        """Read pKa rows from partition_client, sampl7_client or both."""
        return self._get("pka", options)

    def intrinsic_solubility(self, **options):
        """Read intrinsic solubility estimates reported by SAMPL7."""
        return self._get("intrinsic_solubility", options)

    def chemical_stability(self, **options):
        """Read percent remaining in buffer together with the published conditions."""
        return self._get("chemical_stability", options)

    def kinetic_solubility(self, **options):
        """Read kinetic solubility values and limits reported by OpenADMET."""
        return self._get("kinetic_solubility", options)

    def microsomal_clearance(self, **options):
        """Read liver microsomal CLint, optionally for one assay_species."""
        return self._get("microsomal_clearance", options)

    def caco2_permeability(self, **options):
        """Caco-2 apparent permeability A to B in cm/s with the original scale and strict limits."""
        return self._get("caco2_permeability", options)

    def caco2_efflux_ratio(self, **options):
        """Dimensionless Caco-2 efflux ratios and strict limits."""
        return self._get("caco2_efflux_ratio", options)

    def fraction_unbound(self, **options):
        """Percent unbound in mouse plasma, brain and gastrocnemius muscle, by matrix."""
        return self._get("fraction_unbound", options)

    def molar_solubility(self, **options):
        """Read the concentrations derived by BigSolDB, preserving the row conditions."""
        return self._get("molar_solubility", options)


def get(
    query_input,
    *,
    output="value",
    return_indices=False,
    _family=None,
    molecular_system=None,
    selection=UNSET,
    card_type=None,
    entity_assignments=None,
    coordinate_source=None,
    source_policy="captured",
    rcsb_client=None,
    bigsoldb_client=None,
    partition_client=None,
    sampl7_client=None,
    openadmet_client=None,
    ligand_deck=None,
    ligand=None,
    target_deck=None,
    chembl_client=None,
    solvent=None,
    temperature=None,
    ph=None,
    assay_species=None,
    skip_digestion=False,
    **flags,
):
    category = "tiles" if isinstance(query_input, Tile) else "cards"
    kind = _query_kind(query_input, digest_card_type(card_type), _family, category)
    keys = _properties(category, property_names(category, kind), flags)
    _query_options(output, return_indices, skip_digestion=skip_digestion)
    filters = _conditions(keys, solvent, temperature, ph, assay_species)
    from .effect_properties import check_ligand_deck

    check_ligand_deck(ligand_deck, keys)
    if (
        target_deck is not None or chembl_client is not None
    ) and "tested_targets" not in keys:
        raise ArgumentError("A target scope requires tested_targets=True.")
    query = MolecularQuery(
        query_input,
        molecular_system=molecular_system,
        selection=selection,
        card_type=card_type,
        entity_assignments=entity_assignments,
        coordinate_source=coordinate_source,
        source_policy=source_policy,
        rcsb_client=rcsb_client,
        bigsoldb_client=bigsoldb_client,
        partition_client=partition_client,
        sampl7_client=sampl7_client,
        openadmet_client=openadmet_client,
        ligand_deck=ligand_deck,
        ligand=ligand,
        target_deck=target_deck,
        chembl_client=chembl_client,
        skip_digestion=skip_digestion,
        _detach=False,
        _capture_groups=any(PROPERTIES[key].positional for key in keys),
    )
    return query._evaluate(_family, output, return_indices, keys, filters)


_GET_OPTIONS = set(signature(get).parameters) - {"query_input", "_family", "flags"}
_PROPERTY_KEYWORDS = {"field_path", "property_category"} | _GET_OPTIONS
for _name, _definition in PROPERTIES.items():
    if _PROPERTY_KEYWORDS.intersection((_name, *_definition.aliases)):
        raise ValueError(f"Scientific property {_name!r} overlaps a getter option.")
