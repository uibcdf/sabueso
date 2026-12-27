"""Match tested chemical forms and individual source contacts to deposited copies."""

from collections import defaultdict
from copy import deepcopy
from dataclasses import replace

from .compound_recognition import (
    COMPOUND_TYPES,
    NAMED_COMPOUND_TYPES,
    assess_copy,
    captured_representation,
    ccd_code,
    compound_assignment,
    definition_codes,
    graph_matches,
    identity_support,
    native_graph,
)
from .deposited_compounds import match_component
from .ligand_report import _identity_links
from .molecular_properties import _citations
from .source_assertion_store import SourceAssertionStore

RULE = "deposited_ligand_copies@1"


def _result(scope, status, *, reason=None, matches=(), rejected=()):
    return {
        "rule": RULE,
        "scope": scope,
        "status": status,
        "reason": reason,
        "matches": deepcopy(list(matches)),
        "rejected": deepcopy(list(rejected)),
    }


class LigandCopies:
    """One independent CCD comparison per native copy, shared by the protein rows."""

    def __init__(self, deck, assignments):
        self._assignments = assignments or {}
        links = _identity_links(deck, include_bindingdb=True)
        self._anchors = {
            ref: {link["anchor"] for link in facts} for ref, facts in links.items()
        }
        self._members = defaultdict(list)
        self._codes = defaultdict(set)
        for ref, anchors in self._anchors.items():
            if code := ccd_code(ref):
                for anchor in anchors:
                    self._codes[anchor].add(code)
                for link in links[ref]:
                    card = deck.cards[link["member_index"]]
                    if identity_support(ref, card):
                        self._members[code].append(card)
        self._definitions = set(definition_codes(deck.cards)).intersection(
            self._members
        )
        self._copies = defaultdict(list)
        self._stores = {}
        self.unavailable = None

    @property
    def has_cards(self):
        return bool(self._members)

    def accepts(self, kind, code=None):
        if kind in NAMED_COMPOUND_TYPES:
            return (
                bool(self._definitions) if code is None else code in self._definitions
            )
        return kind in COMPOUND_TYPES and (
            bool(self._members) if code is None else code in self._members
        )

    def capture(self, scope, system, tile, components):
        """Retain only checked facts. No reference to the mutable model escapes."""
        from .molecular_query import _subjects

        self._stores[tile.pinned_ref()] = SourceAssertionStore(tile.source_assertions)
        records = {}
        for index, declaration in sorted(components.items()):
            code = declaration["component_id"]
            if not self.accepts(scope.types[index], code):
                continue
            if code not in records:
                members = _subjects(self._members[code], detach=False)
                pins = {m.ref: m for m in members}
                member = next(iter(pins.values())) if len(pins) == 1 else None
                record = captured_representation(member.value) if member else None
                records[code] = member, record
            member, record = records[code]
            assignment = self._assignments.get(scope.entities[index])
            self._copies[code].append(
                self._verify(
                    scope, system, index, declaration, member, record, assignment
                )
            )

    def _verify(self, scope, system, index, declaration, member, record, assignment):
        from .molecular_query import _matches_identifier

        copy = {
            "molecule_index": index,
            **{
                key: declaration[key]
                for key in (
                    "entry",
                    "entry_revision",
                    "file_sha256",
                    "tile_ref",
                    "tile_source_assertion_ids",
                    "component_id",
                    "entity_id",
                    "label_asym_id",
                    "auth_asym_id",
                    "auth_seq_id",
                )
            },
        }
        code = declaration["component_id"]
        if len(self._anchors["pdb.ligand:" + code]) != 1:
            return dict(copy, reason="conflicting_identity")
        if member is None:
            return dict(copy, reason="ambiguous_ligand_card")
        if assignment:
            _, assigned_code, problem = compound_assignment(assignment, captured=True)
            if problem:
                return dict(copy, reason=problem)
            if (assigned_code and assigned_code != code) or not _matches_identifier(
                assignment["identifier"], member
            ):
                return dict(copy, reason="conflicting_assignments")
        if not record or record.get("reason"):
            return dict(
                copy, reason=record["reason"] if record else "unverified_ligand_card"
            )
        self._stores[member.ref] = member.value.source_assertion_store
        copy.update(
            anchor=member.identifier,
            card_ref=member.ref,
            source_assertion_ids=list(
                dict.fromkeys(
                    record["source_assertion_ids"] + record["identity_assertion_ids"]
                )
            ),
        )
        check = assess_copy(
            native_graph(scope.msm, system, index), declaration=declaration
        )
        copy.update(
            {
                k: check[k]
                for k in ("recognition_rule", "recognition_basis", "chemical_check")
            }
        )
        if reason := declaration.get("reason") or check.get("reason"):
            return dict(copy, reason=reason)
        if check["recognition_basis"] == "native_graph" and not graph_matches(
            record, check["normalized_smiles"]
        ):
            return dict(copy, reason="source_chemical_representation_not_verified")
        proof = match_component(member.value, record, declaration)
        if not proof:
            return dict(copy, reason="deposited_component_structure_unverified")
        return dict(copy, rule=proof["rule"])

    def _find(self, binding, scope, codes, *, label=None, conflicts=()):
        coordinate = binding.get("coordinate")
        if not coordinate:
            return _result(
                scope,
                "unverified",
                reason=binding.get("coordinate_status") or "coordinate_unverified",
            )
        if "parent_molecule_index" in coordinate:
            return _result(scope, "unverified", reason="protein_fragment")
        if not any(code in self._members for code in codes):
            return _result(scope, "unverified", reason="ccd_card_required")
        if self.unavailable:
            return _result(scope, "unavailable", reason=self.unavailable)
        matches, rejected = [], []
        for code in sorted(codes):
            for copy in self._copies[code]:
                if label is not None and copy["label_asym_id"] != label:
                    continue
                if any(
                    copy[k] != coordinate[k]
                    for k in ("tile_ref", "file_sha256", "entry_revision", "entry")
                ):
                    continue
                if code in conflicts:
                    rejected.append(dict(copy, reason="conflicting_identity"))
                else:
                    (rejected if "reason" in copy else matches).append(copy)
        if matches:
            return _result(
                scope,
                "partial" if rejected else "verified",
                matches=matches,
                rejected=rejected,
            )
        if rejected:
            return _result(
                scope, "unverified", rejected=rejected, reason=rejected[0]["reason"]
            )
        return _result(scope, "unverified", reason="no_verified_deposited_copy")

    def conflicts(self, card):
        """A conflicting protein glossary can veto a CCD link, never supply one."""
        if card is None:
            return set()
        return {
            code
            for anchor, identity in card.entity_identities.items()
            if anchor.startswith("inchikey:")
            for ref in identity["records"]
            if (code := ccd_code(ref))
            and ref in self._anchors
            and self._anchors[ref] != {anchor}
        }

    def measured(self, row, binding, conflicts):
        """Compare only the exact tested record, even for a grouped activity row."""
        scope = "chemical_form"
        identity = row.get("identity") or {}
        if row["measurement_status"] == "unverified":
            return _result(scope, "unverified", reason="unverified_measurement")
        anchors = self._anchors.get(row["molecule_ref"], set())
        if len(anchors) > 1 or identity.get("status") == "conflicting":
            return _result(scope, "unverified", reason="conflicting_identity")
        if not anchors or anchors != set(identity.get("anchors", [])):
            return _result(scope, "unverified", reason="unresolved_identity")
        (anchor,) = anchors
        # Direct reads carry the checked protein glossary in the row itself.
        conflicts = conflicts.union(
            ccd_code(ref)
            for ref, problem in identity.get("problems", {}).items()
            if problem == "conflicting_identity"
        )
        return self._find(binding, scope, self._codes[anchor], conflicts=conflicts)

    def instance(self, site, binding, conflicts):
        """Only a placed source contact licenses a link to this protein copy."""
        scope = "deposited_instance"
        contacts = site["contact_placements"]
        if not any(c["status"] == "placed" for c in contacts):
            reasons = {c.get("reason", c["status"]) for c in contacts}
            reason = reasons.pop() if len(reasons) == 1 else "no_placed_contact"
            return _result(scope, "unverified", reason=reason)
        if "deposit_assertion_id" in site:
            code, label = ccd_code(site["ligand_ref"]), site["asym_id"]
        else:
            code, label = site["ligand"]["comp_id"], site["ligand"]["asym_id"]
        return self._find(binding, scope, [code], label=label, conflicts=conflicts)

    def citations(self, sources, results):
        """Add model and molecular Card citations to the correct outer item indices."""
        support = defaultdict(lambda: defaultdict(set))
        for index, result in results:
            for copy in result["matches"] + result["rejected"]:
                for key in copy["tile_source_assertion_ids"]:
                    support[copy["tile_ref"]][key].add(index)
                for key in copy.get("source_assertion_ids", ()):
                    support[copy["card_ref"]][key].add(index)
        citations = []
        for source in sources:
            indices = support.get(source.capture_ref, {}).pop(source.assertion_id, None)
            # Empty item_indices already covers the whole answer.
            if indices and source.item_indices:
                indices.update(source.item_indices)
                source = replace(source, item_indices=tuple(sorted(indices)))
            citations.append(source)
        for pin, refs in support.items():
            remaining = {key: sorted(indices) for key, indices in refs.items()}
            citations.extend(_citations(self._stores[pin], remaining, pin))
        return citations
