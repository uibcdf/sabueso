"""Versioned PDB ligand investigation flag rules.

Original saved readings replay the entity policy over their captured inputs.
"""

from collections import defaultdict
from copy import deepcopy

from .errors import ArgumentError
from .experimental_structure_admission_v1 import declaration_scope
from .relationship_store import make_derivation
from .snapshot import canonical_json

RULE = "ligand_investigation_flag@1"
INSTANCE_RULE = "ligand_investigation_flag@2"
_FLAG = "subject_of_investigation"


def validate_rule(value):
    if value is None or isinstance(value, str) and value in (RULE, INSTANCE_RULE):
        return value
    raise ArgumentError(
        f'investigation_flag_rule requires None, "{RULE}" or "{INSTANCE_RULE}".',
        argument="investigation_flag_rule",
    )


def derivation(card, *related_pins, rule=RULE, _pin=None):
    pins = (_pin or card.pinned_ref(), *related_pins) if card.id else related_pins
    return make_derivation(
        rule,
        inputs=list(pins),
        parameters={
            "positive": "at least one supported positive declaration",
            "negative": "every retained declaration explicitly negative and supported",
            "conflict": "supported positive and negative declarations both present",
            **(
                {
                    "inputs": "retained RCSB validation scores at their native positions",
                    "historical_entity_summaries": "native input not retained; unknown",
                }
                if rule == INSTANCE_RULE
                else {}
            ),
        },
    )


def _location(pin, store, ref, path):
    return {
        "format": "card_access_location@1",
        "kind": "card",
        "card_ref": pin,
        "snapshot_id": pin.rsplit("@", 1)[1],
        "segments": [
            {"type": "Key", "value": store},
            {"type": "Record", "value": ref},
            *[
                {"type": "Index" if isinstance(key, int) else "Key", "value": key}
                for key in path
            ],
        ],
    }


def _structure_assertions(card, relationship):
    subject, structure = relationship["subject_ref"], relationship["object_ref"]
    for key in dict.fromkeys(relationship.get("source_assertion_ids") or ()):
        assertion = card.source_assertion_store.get(key)
        if (
            assertion is None
            or assertion.get("field_path") != "relationships.has_structure"
        ):
            continue
        source = assertion.get("source")
        stated = assertion.get("asserted_value")
        if (
            not isinstance(source, dict)
            or source.get("name") != "RCSB PDB"
            or source.get("record_id")
            not in (structure, structure.removeprefix("pdb:"))
            or assertion.get("subject_ref") not in (subject, structure)
            or not isinstance(stated, dict)
            or stated.get("subject_ref", subject) != subject
            or stated.get("object_ref", structure) != structure
        ):
            continue
        yield key, stated


def _projected_source(stated):
    field = "nonpolymer_entities" if "nonpolymer_entities" in stated else "ligands"
    return ("asserted_value", field), stated.get(field)


def _projected_component(row):
    # Contacts appended to the relationship have a separate derivation.
    return canonical_json(
        {key: value for key, value in row.items() if key != "instances"}
    )


def _component_rows(rows):
    for index, row in enumerate(rows if isinstance(rows, list) else ()):
        if (
            isinstance(row, dict)
            and isinstance(row.get("comp_id"), str)
            and row["comp_id"]
        ):
            yield index, row


def _declaration(pin, relationship, source, path, row):
    flag = row.get(_FLAG)
    if source is None:
        state = "support_unavailable"
    elif _FLAG not in row:
        state = "not_stated"
    elif flag is None:
        state = "stated_null"
    elif type(flag) is bool:
        state = "declared"
    else:
        state = "unrecognized"
    return {
        "component_ref": f"pdb.ligand:{row['comp_id']}",
        "relationship_id": relationship["id"],
        "source_assertion_id": source,
        "location": _location(
            pin,
            "source_assertion_store" if source is not None else "relationship_store",
            source if source is not None else relationship["id"],
            path,
        ),
        "state": state,
        "value": deepcopy(flag),
    }


def _structure_relationships(card):
    scope = declaration_scope(card)
    if scope["reason"] is not None:
        return
    for relationship in card.relationships("has_structure"):
        structure = relationship["object_ref"]
        if (
            relationship["subject_ref"] == scope["subject_ref"]
            and isinstance(structure, str)
            and structure.startswith("pdb:")
        ):
            yield relationship


def _unsupported_qualifiers(relationship, supported):
    primary = (relationship.get("qualifiers") or {}).get("ligands")
    alternatives = (relationship.get("qualifier_conflicts") or {}).get("ligands") or ()
    lists = [(("qualifiers", "ligands"), primary)]
    primary_key = canonical_json(primary)
    lists.extend(
        (("qualifier_conflicts", "ligands", index), rows)
        for index, rows in enumerate(alternatives)
        if canonical_json(rows) != primary_key
    )
    for path, rows in lists:
        for index, row in _component_rows(rows):
            if _projected_component(row) not in supported:
                yield (*path, index), row


def declarations_by_component(card, *, rule=RULE, _pin=None):
    """Index admitted declarations by exact CCD component and structure."""
    if rule == INSTANCE_RULE:
        from . import ligand_investigation_v2

        return ligand_investigation_v2.declarations_by_component(card, _pin=_pin)
    groups = defaultdict(lambda: defaultdict(list))
    relationships = tuple(_structure_relationships(card))
    if not relationships:
        return groups
    pin = _pin or card.pinned_ref()
    for relationship in relationships:
        structure = relationship["object_ref"]
        supported = set()
        for source, stated in _structure_assertions(card, relationship):
            path, rows = _projected_source(stated)
            for index, row in _component_rows(rows):
                supported.add(_projected_component(row))
                declaration = _declaration(
                    pin, relationship, source, (*path, index), row
                )
                groups[declaration["component_ref"]][structure].append(declaration)

        # Keep original mapped declarations visible when their precise source
        # row is unavailable. They contribute unknown rather than a truth value.
        for path, row in _unsupported_qualifiers(relationship, supported):
            declaration = _declaration(pin, relationship, None, path, row)
            groups[declaration["component_ref"]][structure].append(declaration)
    return groups


def summarize(by_component, records):
    """Use the original declaration list for every explicitly linked component."""
    by_structure = defaultdict(list)
    for record in sorted(records):
        for structure, declarations in by_component.get(record, {}).items():
            by_structure[structure].extend(declarations)
    results = {}
    for structure, declarations in sorted(by_structure.items()):
        values = {row["value"] for row in declarations if row["state"] == "declared"}
        unknown = sum(row["state"] != "declared" for row in declarations)
        results[structure] = {
            "value": True if True in values else None if unknown else False,
            "conflict": values == {False, True},
            "unknown_count": unknown,
            "declarations": declarations,
        }
    return results
