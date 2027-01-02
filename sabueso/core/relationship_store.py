"""Relationship records and the RelationshipStore.

A Relationship is first-class, traceable knowledge linking a subject to an object through
a predicate, with qualifiers. It is supported either by the SourceAssertions of sources
that state it, or by a derivation record when Sabueso infers it. Derived relationships
never masquerade as SourceAssertions (see ``devguide/SCIENTIFIC_POTENTIAL.md`` and the
EntityResolver contract in ``devguide/archive/entity_resolver.md``).
"""

from __future__ import annotations

import copy
import hashlib
import json
from typing import Any, Dict, List, Optional, TypedDict

from .errors import SchemaError

# MVP predicate vocabulary (uibcdf/sabueso#6). Extend deliberately, not ad hoc.
PREDICATES = frozenset(
    {
        "same_as",
        "possibly_same_as",
        "isoform_of",
        "superseded_by",
        "has_structure",
        "has_assembly",  # PDB entry Tile -> deposited assembly declaration
        "interface_of",  # source-numbered interface -> its captured assembly
        "observed_in",  # molecular entity -> deposit, scoped to one deposited entity
        "has_predicted_structure",  # protein -> predicted model (AlphaFold DB), #57
        "engages",  # protein -> molecule: residues and mechanism a paper states, #61
        "annotated_with",  # protein -> GO term
        "classified_in",  # protein -> family / domain / superfamily / site entry
        "interacts_with",  # protein -> protein (physical interaction, e.g. IntAct)
        "functionally_associated_with",  # protein -> protein (STRING functional link)
        "has_bioactivity",  # protein -> molecule (one measured activity, e.g. ChEMBL)
        "has_ligand_site",  # protein -> PDB ligand (residues it contacts, e.g. PDBe-KB)
        "has_interface_with",  # protein -> partner chain (interface residues, PDBe-KB)
        "described_in",  # protein -> publication (pubmed:, doi:), e.g. UniProt references
        "investigated_for",  # molecule -> disease term (ChEMBL drug indication), #81
        "tested_in",  # molecule -> clinical trial (nct:), cited by an indication, #81
        "associated_with",  # protein -> disease term (DISEASES, per channel), #82
        "participates_in",  # protein -> pathway or reaction (Reactome), #83
        "subclass_of",  # disease -> broader disease term (MONDO is_a), #90
        "mentioned_in",  # protein -> publication whose text states its accession, #92
        "structure_mentioned_in",  # protein -> publication mentioning a stated structure
        "ortholog_of",  # protein -> protein (OMA pairwise orthology), #83
        "clustered_with",  # protein -> protein or UniParc sequence (UniRef90), #103
        "cites",  # clinical study Tile -> publication Tile
        "reported_in",  # assay Tile -> publication stated through an activity
        "tests_molecule",  # assay Tile -> stated compound in an activity row
    }
)

# Qualifiers that distinguish two relationships with the same subject, predicate and
# object, and therefore take part in the relationship id. has_structure is identified by
# the (protein, structure) pair: UniProt cross-references do not name polymer entities,
# so entity-level details are qualifiers and sources stating the pair can agree.
IDENTITY_QUALIFIERS: Dict[str, tuple] = {
    "observed_in": ("entity_id",),
    "cites": ("role", "occurrence"),
    "reported_in": ("activity_id",),
    "tests_molecule": ("activity_id",),
    "structure_mentioned_in": ("structure_ref",),
    "isoform_of": ("isoform",),
    # One relationship per measurement: the same molecule is often measured several
    # times (assays, papers), and each measurement keeps its own support and context.
    "has_bioactivity": ("activity_id",),
    # One relationship per curated statement: two papers can state engagements of the
    # same molecule (#61).
    "engages": ("statement_id",),
    # One per source, channel and Ensembl protein or gene: a curated association and a
    # text-mined co-mention of one disease, or DISEASES's and Open Targets', are
    # separate statements (#82).
    "associated_with": ("source", "channel", "via_protein", "via_gene"),
    # One per OMA protein: identical proteins of several strains share one UniProt
    # entry, and each genome's ortholog keeps its species and OMA id (#83).
    "ortholog_of": ("oma_id",),
}


class Derivation(TypedDict, total=False):
    """How Sabueso inferred a relationship: never a SourceAssertion."""

    rule: str
    inputs: List[str]
    parameters: Dict[str, Any]
    sabueso_version: str


class Relationship(TypedDict, total=False):
    id: str
    subject_ref: str
    predicate: str
    object_ref: str
    qualifiers: Dict[str, Any]
    qualifier_conflicts: Dict[
        str, List[Any]
    ]  # values that supporting sources disagree on
    source_assertion_ids: List[str]
    derivation: Derivation
    derivation_applications: List[Dict[str, Any]]


def _application(relationship: Relationship, binding: str) -> Dict[str, Any]:
    """Retain one derivation with its output, or explicitly unknown old context.

    Qualifiers are the whole recorded output context, not a claim that every
    qualifier was derived. A rule's parameters may declare a narrower scope.
    """
    return copy.deepcopy(
        {
            "binding": binding,
            "derivation": relationship["derivation"],
            "qualifiers": relationship.get("qualifiers", {}),
            "source_assertion_ids": relationship.get("source_assertion_ids", []),
            **(
                {"qualifier_conflicts": relationship["qualifier_conflicts"]}
                if "qualifier_conflicts" in relationship
                else {}
            ),
        }
    )


def _applications(relationship: Relationship) -> List[Dict[str, Any]]:
    if "derivation_applications" in relationship:
        return relationship["derivation_applications"]
    if relationship.get("derivation"):
        # A legacy record may already have lost or combined applications. Its
        # selected derivation cannot certify any of its retained alternatives.
        return [_application(relationship, "recorded_context")]
    return []


def _merge_applications(first: Relationship, second: Relationship) -> None:
    applications = _applications(first) + _applications(second)
    if applications:
        # Exact JSON equality, including original input lists and output context.
        # Never union independent executions into a newly invented input set.
        keyed = {
            json.dumps(item, sort_keys=True, ensure_ascii=True): item
            for item in applications
        }
        first["derivation_applications"] = copy.deepcopy(
            [keyed[key] for key in sorted(keyed)]
        )


def generate_relationship_id(
    subject_ref: str,
    predicate: str,
    object_ref: str,
    qualifiers: Dict[str, Any] | None = None,
) -> str:
    """Deterministic id from subject, predicate, object and identity qualifiers."""
    keys = IDENTITY_QUALIFIERS.get(predicate, ())
    identity = {k: (qualifiers or {}).get(k) for k in keys}
    payload = json.dumps(
        [subject_ref, predicate, object_ref, identity],
        sort_keys=True,
        ensure_ascii=True,
        default=str,
    )
    return "REL_" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def make_derivation(
    rule: str,
    inputs: List[str] | None = None,
    parameters: Dict[str, Any] | None = None,
    *,
    _producer_version: str | None = None,
) -> Derivation:
    """Derivation record for a relationship Sabueso infers."""
    from sabueso import __version__

    return {
        "rule": rule,
        "inputs": list(inputs or []),
        "parameters": copy.deepcopy(parameters or {}),
        "sabueso_version": __version__
        if _producer_version is None
        else _producer_version,
    }


def make_relationship(
    subject_ref: str,
    predicate: str,
    object_ref: str,
    qualifiers: Dict[str, Any] | None = None,
    source_assertion_ids: List[str] | None = None,
    derivation: Derivation | None = None,
) -> Relationship:
    """Build a Relationship, asserted (SourceAssertion ids) and/or derived (derivation)."""
    if predicate not in PREDICATES:
        raise SchemaError(f"Unknown relationship predicate: {predicate!r}")
    if not subject_ref or not object_ref:
        raise SchemaError("A relationship needs both subject_ref and object_ref.")
    if not source_assertion_ids and not derivation:
        raise SchemaError(
            "A relationship must be supported by SourceAssertions or a derivation record."
        )
    relationship: Relationship = {
        "id": generate_relationship_id(subject_ref, predicate, object_ref, qualifiers),
        "subject_ref": subject_ref,
        "predicate": predicate,
        "object_ref": object_ref,
        "qualifiers": copy.deepcopy(qualifiers or {}),
    }
    if source_assertion_ids:
        relationship["source_assertion_ids"] = list(dict.fromkeys(source_assertion_ids))
    if derivation:
        relationship["derivation"] = copy.deepcopy(derivation)
        relationship["derivation_applications"] = [
            _application(relationship, "original_output")
        ]
    return relationship


def _same_qualifier_value(first: Any, second: Any) -> bool:
    """Compare raw qualifier alternatives without Python's numeric coercion."""
    if type(first) is not type(second):
        return False
    if isinstance(first, dict):
        return first.keys() == second.keys() and all(
            _same_qualifier_value(value, second[key]) for key, value in first.items()
        )
    if isinstance(first, (list, tuple)):
        return len(first) == len(second) and all(
            _same_qualifier_value(left, right) for left, right in zip(first, second)
        )
    return first == second


class RelationshipStore:
    """Registry of the Relationships carried by a card (subject side)."""

    def __init__(self, relationships: List[Relationship] | None = None) -> None:
        self.store: Dict[str, Relationship] = {}
        for relationship in relationships or []:
            self.add(relationship)

    def add(self, relationship: Relationship) -> str:
        """Add a relationship; the same relationship from another source merges support."""
        rel_id = relationship.get("id") or generate_relationship_id(
            relationship["subject_ref"],
            relationship["predicate"],
            relationship["object_ref"],
            relationship.get("qualifiers"),
        )
        existing = self.store.get(rel_id)
        if existing is None:
            # Copy so that merging support later never mutates the caller's record.
            stored = copy.deepcopy(relationship)
            stored["id"] = rel_id
            self.store[rel_id] = stored
            return rel_id
        # Capture each basis before changing either relationship's output context.
        _merge_applications(existing, relationship)
        ids = existing.get("source_assertion_ids", []) + relationship.get(
            "source_assertion_ids", []
        )
        if ids:
            existing["source_assertion_ids"] = list(dict.fromkeys(ids))
        if "derivation" in relationship and "derivation" not in existing:
            existing["derivation"] = copy.deepcopy(relationship["derivation"])
        qualifiers = existing.setdefault("qualifiers", {})
        for key, value in relationship.get("qualifiers", {}).items():
            if key not in qualifiers:
                qualifiers[key] = copy.deepcopy(value)
            elif not _same_qualifier_value(qualifiers[key], value):
                # Sources disagree on a qualifier: keep every value visible.
                seen = existing.setdefault("qualifier_conflicts", {}).setdefault(
                    key, [qualifiers[key]]
                )
                if not any(_same_qualifier_value(value, other) for other in seen):
                    seen.append(copy.deepcopy(value))
        for key, values in relationship.get("qualifier_conflicts", {}).items():
            seen = existing.setdefault("qualifier_conflicts", {}).setdefault(
                key, [copy.deepcopy(qualifiers[key])] if key in qualifiers else []
            )
            for value in values:
                if not any(_same_qualifier_value(value, other) for other in seen):
                    seen.append(copy.deepcopy(value))
        return rel_id

    def get(self, relationship_id: str) -> Optional[Relationship]:
        return self.store.get(relationship_id)

    def find(
        self,
        subject_ref: str | None = None,
        predicate: str | None = None,
        object_ref: str | None = None,
    ) -> List[Relationship]:
        return [
            r
            for r in self.store.values()
            if (subject_ref is None or r["subject_ref"] == subject_ref)
            and (predicate is None or r["predicate"] == predicate)
            and (object_ref is None or r["object_ref"] == object_ref)
        ]

    def to_list(self) -> List[Relationship]:
        return list(self.store.values())
