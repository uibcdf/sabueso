"""Navigate from a declared instance to a supplied CCD-supported molecule Card."""

import re

from .card_access import _Entry
from .card_context_navigation import _destination, _link_view, _location, _record
from .card_ligand_instances_v1 import TOPIC, context
from .errors import ArgumentError, StorageError

RULE = "ligand_instance_component_links@1"


def _detail_location(view):
    origin = view._origin
    if origin is None or origin._field_panel != TOPIC:
        return None
    location = view._selection._target.get("location")
    if not location:
        return None
    _, location = view._explorer.access._resolve(location)
    if any(entry.location == location for entry in origin._selected):
        return location
    return None


def _rows(value, key):
    rows = value.get(key) if isinstance(value, dict) else None
    return (
        (row for row in rows if isinstance(row, dict)) if isinstance(rows, list) else ()
    )


def _assertions(capture, relationship):
    refs = relationship.get("source_assertion_ids")
    if isinstance(refs, list):
        for row in capture.data["source_assertion_store"]:
            if row["id"] in refs:
                yield row


def _declares_instance(value, component, instance):
    if not any(
        ligand.get("comp_id") == component
        for ligand in _rows(value, "nonpolymer_entities")
    ):
        return False
    return any(
        neighbor.get("ligand_comp_id") == component
        and neighbor.get("ligand_asym_id") == instance
        for polymer in _rows(value.get("ligand_contact_inputs"), "polymer_entities")
        for chain in _rows(polymer, "polymer_entity_instances")
        for neighbor in _rows(chain, "rcsb_ligand_neighbors")
    )


def _structural_sources(capture, relationship, component, instance):
    structure = relationship["object_ref"]
    if (
        relationship.get("qualifier_conflicts")
        or not isinstance(structure, str)
        or not re.fullmatch(r"pdb:[A-Za-z0-9]{4}", structure)
        or not isinstance(instance, str)
        or not instance
    ):
        return []
    sources = []
    for assertion in _assertions(capture, relationship):
        value = assertion.get("asserted_value")
        source = assertion.get("source", {})
        if (
            assertion.get("subject_ref") == structure
            and assertion.get("field_path") == "relationships.has_structure"
            and source.get("name") == "RCSB PDB"
            and source.get("record_id") == structure.removeprefix("pdb:")
            and isinstance(value, dict)
            and value.get("subject_ref") == relationship["subject_ref"]
            and value.get("object_ref") == structure
            and _declares_instance(value, component, instance)
        ):
            sources.append(_record(capture, "source_assertion_store", assertion["id"]))
    return sources


def _ccd_paths(access, component, target):
    paths, blocked = [], []
    for _, capture in sorted(access._captures.items()):
        for row in capture.data["relationship_store"]:
            anchor = row.get("object_ref")
            if (
                row.get("subject_ref") != target
                or row.get("predicate") != "same_as"
                or not isinstance(anchor, str)
                or not re.fullmatch(r"inchikey:[A-Z]{14}-[A-Z]{10}-[A-Z]", anchor)
            ):
                continue
            sources = []
            for assertion in _assertions(capture, row):
                source = assertion.get("source", {})
                value = assertion.get("asserted_value")
                compound = value.get("chem_comp") if isinstance(value, dict) else None
                if (
                    assertion.get("subject_ref") == target
                    and assertion.get("field_path") == "relationships.same_as"
                    and source.get("name") == "PDB CCD"
                    and source.get("record_id") == component
                    and isinstance(compound, dict)
                    and compound.get("id") == component
                    and value.get("object_ref") == anchor
                ):
                    sources.append(
                        _record(capture, "source_assertion_store", assertion["id"])
                    )
            if sources:
                (blocked if row.get("qualifier_conflicts") else paths).append(
                    {
                        "subject_ref": target,
                        "object_ref": anchor,
                        "location": _record(capture, "relationship_store", row["id"]),
                        "source_assertions": sources,
                        "basis": "pdb_ccd_stated_same_as",
                    }
                )
    return paths, blocked


def _link(explorer, location):
    access = explorer.access
    instance, _ = access._resolve(location)
    relationship, ligand = context(explorer, _Entry(location, "", instance))
    component = ligand.get("comp_id")
    target = (
        f"pdb.ligand:{component}"
        if isinstance(component, str) and re.fullmatch(r"[A-Za-z0-9]{1,5}", component)
        else None
    )
    structural = (
        _structural_sources(
            access._focal, relationship, component, instance.get("asym_id")
        )
        if target is not None
        else []
    )
    paths, blocked = _ccd_paths(access, component, target) if structural else ([], [])
    anchors = {path["object_ref"] for path in paths}
    card_ids = {f"sabueso:small_molecule:{anchor}" for anchor in anchors}
    candidates = [
        {
            "capture": key,
            "location": _location(capture),
            "basis": "pdb_ccd_stated_same_as",
        }
        for key, capture in sorted(access._captures.items())
        if capture.data["meta"].get("entity_type") == "small_molecule"
        and capture.data["meta"].get("card_id") in card_ids
    ]
    availability = "available"
    if not structural:
        availability = "structure_support_unavailable"
    elif blocked or len(anchors) > 1 or len(candidates) > 1:
        availability = "ambiguous"
    elif not paths:
        availability = "component_support_unavailable"
    elif not candidates:
        availability = "context_not_supplied"
    return {
        "rule": RULE,
        "role": "ligand_component",
        "label": "Open ligand Card",
        "target_ref": target,
        "availability": availability,
        "support": [
            {"basis": "original_assertion", "location": assertion}
            for assertion in structural
        ],
        "paths": paths,
        "blocked_paths": blocked,
        "candidates": candidates,
    }


def follows_instance(view, candidate):
    origin = candidate._origin
    return (
        origin is not None
        and candidate._explorer._origin is origin
        and origin._origin is view
        and candidate.title == "Card overview"
        and origin._link_panel
        and origin.native_payload.get("rule") == RULE
    )


def _retained_destination(view):
    return next(
        (
            candidate
            for candidate in view._explorer._session.get("original_nodes", {}).values()
            if follows_instance(view, candidate)
        ),
        None,
    )


def presentation(view):
    location = _detail_location(view)
    if location is None:
        return None
    if view._explorer.mode == "saved":
        return {"state": "available"} if _retained_destination(view) else None
    return {"state": _link(view._explorer, location)["availability"]}


def open_card(view):
    location = _detail_location(view)
    if location is not None:
        explorer = view._explorer
        if explorer.mode == "saved":
            destination = _retained_destination(view)
            if destination is not None:
                return destination
        else:
            link = _link(explorer, location)
            if link["availability"] == "available":
                origin = _link_view(
                    explorer,
                    [link],
                    view,
                    "Declared ligand component",
                    source_location=location,
                    rule=RULE,
                )
                return _destination(explorer, link["candidates"][0], origin)
    raise ArgumentError("This instance has no unique retained ligand Card to open.")


def verify_links(view):
    from .card_exploration_verification import equal

    explorer, payload = view._explorer, view.native_payload
    origin = view._origin
    location = _detail_location(origin) if origin is not None else None
    if not (
        location is not None
        and origin._explorer.access is explorer.access
        and equal(payload["source_location"], location)
        and payload["focal"] == explorer.access._focal_key
        and payload["inputs"] == explorer.context["captures"]
    ):
        raise StorageError(
            "Ligand component navigation has a different originating instance."
        )
    link = _link(explorer, location)
    if link["availability"] != "available" or not equal(payload["links"], [link]):
        raise StorageError("Original ligand component source or destination differs.")


def verify_destination(view):
    parent = view._explorer._origin
    if parent is None or not parent._link_panel:
        return
    payload = parent.native_payload
    if payload.get("rule") == RULE and (
        len(payload["links"]) != 1
        or [candidate["capture"] for candidate in payload["links"][0]["candidates"]]
        != [view._explorer.access._focal_key]
    ):
        raise StorageError(
            "Ligand Card differs from its original captured destination."
        )
