"""Read investigation flags from the retained RCSB validation-score rows."""

from collections import defaultdict
from copy import deepcopy

from .ligand_investigation import (
    _FLAG,
    _component_rows,
    _location,
    _projected_component,
    _projected_source,
    _structure_assertions,
    _structure_relationships,
    _unsupported_qualifiers,
)

_INPUTS = "ligand_investigation_inputs"
_ENTITIES = "nonpolymer_entities"
_INSTANCES = "nonpolymer_entity_instances"
_SCORES = "rcsb_nonpolymer_instance_validation_score"
_NATIVE_FLAG = "is_subject_of_investigation"


def _members(record, path, field):
    """Yield exact collection members or the smallest retained node for a gap."""
    if not isinstance(record, dict):
        yield path, record, "stated_null" if record is None else "unrecognized"
    elif field not in record:
        yield path, None, "not_stated"
    else:
        value = record[field]
        field_path = (*path, field)
        if isinstance(value, list):
            if value:
                for index, member in enumerate(value):
                    yield (*field_path, index), member, None
            else:
                yield field_path, None, "empty"
        else:
            yield field_path, value, "stated_null" if value is None else "unrecognized"


def _scores(entity, path):
    for instance_path, instance, gap in _members(entity, path, _INSTANCES):
        if gap is not None:
            yield instance_path, _INSTANCES, gap, None, instance
            continue
        for score_path, score, gap in _members(instance, instance_path, _SCORES):
            if gap is not None:
                yield score_path, _SCORES, gap, None, score
            elif not isinstance(score, dict):
                state = "stated_null" if score is None else "unrecognized"
                yield score_path, _NATIVE_FLAG, state, None, score
            elif _NATIVE_FLAG not in score:
                yield score_path, _NATIVE_FLAG, "not_stated", None, None
            else:
                flag = score[_NATIVE_FLAG]
                if isinstance(flag, str) and flag in ("Y", "N"):
                    state, value = "declared", flag == "Y"
                else:
                    state = "stated_null" if flag is None else "unrecognized"
                    value = None
                yield (*score_path, _NATIVE_FLAG), _NATIVE_FLAG, state, value, flag


def _native_entities(stated):
    capture = stated.get(_INPUTS)
    records = capture.get(_ENTITIES) if isinstance(capture, dict) else None
    for index, entity in enumerate(records if isinstance(records, list) else ()):
        if not isinstance(entity, dict):
            continue
        ids = entity.get("rcsb_nonpolymer_entity_container_identifiers")
        component = ids.get("nonpolymer_comp_id") if isinstance(ids, dict) else None
        if isinstance(component, str) and component:
            yield component, ("asserted_value", _INPUTS, _ENTITIES, index), entity


def _reference(relationship, source, component):
    return {
        "component_ref": f"pdb.ligand:{component}",
        "relationship_id": relationship["id"],
        "source_assertion_id": source,
    }


def _fallback(pin, relationship, source, path, row, state):
    return {
        **_reference(relationship, source, row["comp_id"]),
        "location": _location(
            pin,
            "source_assertion_store" if source is not None else "relationship_store",
            source if source is not None else relationship["id"],
            path,
        ),
        "basis": "entity_summary",
        "field": _FLAG,
        "state": state,
        "value": None,
        "reported_value": deepcopy(row.get(_FLAG)),
    }


def _assertion_rows(pin, relationship, source, stated, supported):
    native_components = set()
    for component, entity_path, entity in _native_entities(stated):
        native_components.add(component)
        reference = _reference(relationship, source, component)
        for path, field, state, value, reported in _scores(entity, entity_path):
            yield {
                **reference,
                "location": _location(pin, "source_assertion_store", source, path),
                "basis": "native_validation",
                "field": field,
                "state": state,
                "value": value,
                "reported_value": deepcopy(reported),
            }
    path, rows = _projected_source(stated)
    for index, row in _component_rows(rows):
        supported.add(_projected_component(row))
        if row["comp_id"] not in native_components:
            state = (
                "native_component_not_retained"
                if _INPUTS in stated
                else "native_inputs_not_retained"
            )
            yield _fallback(pin, relationship, source, (*path, index), row, state)


def declarations_by_component(card, *, _pin=None):
    """Keep one decision input per retained score or unresolved input."""
    groups = defaultdict(lambda: defaultdict(list))
    relationships = tuple(_structure_relationships(card))
    if not relationships:
        return groups
    pin = _pin or card.pinned_ref()
    for relationship in relationships:
        structure = relationship["object_ref"]
        supported = set()
        for source, stated in _structure_assertions(card, relationship):
            for declaration in _assertion_rows(
                pin, relationship, source, stated, supported
            ):
                groups[declaration["component_ref"]][structure].append(declaration)
        for path, row in _unsupported_qualifiers(relationship, supported):
            declaration = _fallback(
                pin, relationship, None, path, row, "support_unavailable"
            )
            groups[declaration["component_ref"]][structure].append(declaration)
    return groups
