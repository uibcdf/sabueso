"""Bounded human projections of native Card fields, cells and source edges.

This is presentation, not another scientific reader. Original items, states,
locations, units and support remain authoritative in the native view. Previews
are explicitly incomplete; Open and Sources keep the exact native bindings.
"""

from __future__ import annotations

import re

from sabueso.core.card_exploration_render import preview
from sabueso.core.card_knowledge_comparison_dispatch import (
    ADAPTER as COMPARISON_ADAPTER,
)

CELL_LIMIT = 8
TEXT_LIMIT = 240


def _cell(item, name, cell):
    from sabueso.core.card_exploration import Cell
    from sabueso.core.card_exploration_storage import _cell_record

    # Reuse the original Card codec to establish physical meaning; a textual
    # number or an arbitrary dictionary does not become a physical quantity.
    value = cell._value if type(cell) is Cell else cell.value
    record = (
        _cell_record(item, name, cell)
        if value is not None
        and not isinstance(value, (str, dict, list, tuple, int, float, bool))
        else {"encoding": "json"}
    )
    result = {
        "column": name,
        "text": preview(value, TEXT_LIMIT),
        "state": cell.state,
        "reason": cell.reason,
        "filterable": isinstance(value, str) and name in item._view.schema["columns"],
        "quantity": None,
    }
    if record["encoding"] == "quantity_record":
        import pyunitwizard as puw

        unit = record["unit"]
        result.update(
            text=f"{preview(puw.get_value(value, to_unit=unit), TEXT_LIMIT)} {unit}",
            quantity={
                "field": record["field"],
                "unit": unit,
                "record": record["value"],
            },
            filterable=name in item._view.schema["columns"],
        )
    return result


def knowledge_comparison(view):
    """Show the exact input pins on the comparison and its original readings."""
    seen = set()
    while view is not None and id(view) not in seen:
        result = view._selection._scientific
        if result is not None:
            if result.wire.get("context", {}).get("adapter") != COMPARISON_ADAPTER:
                return None
            inputs = result.native["inputs"]
            return {
                "first": inputs["self"],
                "second": inputs["other"],
                "rule": result.native["rule"]["rule"],
            }
        seen.add(id(view))
        view = view._origin or view._explorer._origin
    return None


def _comparison_field_preview(item):
    row = item._entry.value["item"]
    status = row["status"]
    states = {
        "only_self": "Present in the first capture",
        "only_other": "Present in the second capture",
        "ambiguous": "Ambiguous identity candidates",
    }
    display = []
    for side, column, missing_status in (
        ("self", "first_value", "only_other"),
        ("other", "second_value", "only_self"),
    ):
        value = row[side]
        missing = status == missing_status
        if missing:
            text = "No value recorded in this capture"
        elif (
            isinstance(value, dict)
            and value.keys() == {"value", "unit"}
            and isinstance(value["unit"], str)
        ):
            text = f"{preview(value['value'], TEXT_LIMIT)} {preview(value['unit'])}"
        else:
            text = preview(value, TEXT_LIMIT)
        display.append(
            {
                "column": column,
                "text": text,
                "state": "not_stated" if missing else "present",
                "reason": None,
                "filterable": False,
                "quantity": None,
            }
        )
    cells = item.cells
    state = _cell(item, "state", cells["state"])
    state["text"] = states.get(status, status.replace("_", " "))
    if row.get("ambiguous") and status != "ambiguous":
        state["text"] += " · Ambiguous identity candidates"
    display.append(state)
    return {"cells": display, "cell_count": len(cells), "complete": False}


def item_preview(item, comparison=None):
    if comparison and item.kind == "knowledge_field":
        return _comparison_field_preview(item)
    cells = item.cells
    names = [name for name in cells if name not in ("label", "kind", "type")]
    from ._association_presentation import applies

    # Keep the finite native identity/support cells beside source/channel.
    limit = 11 if applies(item._view) else CELL_LIMIT
    result = {
        "cells": [_cell(item, name, cells[name]) for name in names[:limit]],
        "cell_count": len(names),
        "complete": len(names) <= limit,
    }
    if (
        item._view._record_panel == "activity_context"
        and item.kind == "activity_context_record"
    ):
        relation = cells["relation"]
        if relation.state == "present" and isinstance(relation.value, str):
            result["measurement_relation"] = preview(relation.value, TEXT_LIMIT)
    return result


def item_actions(item, comparison=None):
    """Name existing actions from their original role or typed source location."""
    from ._record_queries import reference_query

    if item._view._link_panel:
        link = item._entry.value
        if link["availability"] != "available":
            return {}
        if comparison and link.get("rule") == "knowledge_comparison_links@1":
            if link["role"] == "source" and len(link["candidates"]) == 1:
                capture = link["candidates"][0].get("capture")
                for side in ("first", "second"):
                    if capture == comparison[side]:
                        return {
                            "display_label": f"{side.capitalize()} capture · {item.label}",
                            "open_label": "Open original source",
                        }
        if link.get("rule") == "molecule_activity_context_links@1":
            labels = {
                "assay_context": "Open original assay",
                "publication_context": "Open full publication",
            }
            if link["role"] in labels:
                return {
                    "open_label": labels[link["role"]],
                    "activity_destination": link["role"],
                }
        if link["role"] == "entity":
            record = reference_query(link["target_ref"])
            if record and record["kind"] == "pdb_ligand":
                return {"open_label": "Open retained ligand"}
    elif comparison and item.kind == "knowledge_field":
        return {"related_label": "Original sources"}
    elif (
        item._view._record_panel == "activity_context"
        and item.kind == "activity_context_record"
    ):
        return {"related_label": "Activity sources"}
    else:
        location = item._entry.location
        segments = location.get("segments", ())
        if (
            location["kind"] == "card"
            and len(segments) == 2
            and segments[0] == {"type": "Key", "value": "entities"}
            and segments[1]["type"] == "Key"
        ):
            record = reference_query(segments[1]["value"])
            if record and record["kind"] == "pdb_ligand":
                return {"related_label": "Ligand context"}
    return {}


def activity_source_summary(view, native):
    """Show the original citation or a single assay above its complete reader."""
    context = view.context
    if context.get("adapter") != "molecule_activity_context_links@1":
        return None
    role = context.get("activity_context")
    if role == "assay_context":
        if isinstance(native, list):
            if len(native) != 1:
                return None
            native = native[0]
        data = native.get("assay", native) if isinstance(native, dict) else None
        heading = "Original assay"
        labels = (
            ("id", "Assay ID"),
            ("description", "Description"),
            ("organism", "Organism"),
        )
    elif role == "publication_context":
        data = native.get("publication", native) if isinstance(native, dict) else None
        heading = "Publication"
        labels = (
            ("title", "Title"),
            ("pubmed", "PubMed ID"),
            ("journal", "Journal"),
            ("year", "Year"),
        )
    else:
        return None
    if not isinstance(data, dict):
        return None
    fields = [
        {"label": label, "text": preview(value, limit=400)}
        for key, label in labels
        if type(value := data.get(key)) in (str, int) and value != ""
    ]
    return {"heading": heading, "fields": fields} if fields else None


def publication_assay_options(view):
    """Return assay links from this publication's original activity link panel."""
    from sabueso.core.card_exploration_molecule_activity import LINK_RULE, is_context
    from sabueso.core.card_molecule_activity_operations_v1 import has_item_operation

    if not is_context(view) or view._context_override["activity_context"] != (
        "publication_context"
    ):
        return None
    parent = view.back()
    if not (
        parent._link_panel
        and is_context(parent)
        and parent._context_override["activity_context"] == "links"
    ):
        return None
    options = []
    for item in parent.items():
        link = item._entry.value
        if link.get("rule") != LINK_RULE or link["role"] != "assay_context":
            continue
        state, label = link["availability"], "Assay context"
        if state == "available":
            native, _ = parent.explorer.access._resolve(
                link["candidates"][0]["location"]
            )
            rows = native if isinstance(native, list) else [native]
            assays = [
                assay
                for row in rows
                if isinstance(row, dict)
                and isinstance(assay := row.get("assay", row), dict)
                and assay
            ]
            if not assays:
                state = "missing_prerequisite"
            elif len(assays) == 1:
                identifier = assays[0].get("id")
                if isinstance(identifier, str) and identifier:
                    label = (
                        "Assay · "
                        + (
                            "ChEMBL · "
                            if re.fullmatch(r"CHEMBL[0-9]+", identifier)
                            else ""
                        )
                        + preview(identifier, limit=80)
                    )
            else:
                label = f"Assay context · {len(assays)} retained records"
            if (
                state == "available"
                and parent.explorer.mode == "saved"
                and not has_item_operation(item, "open")
            ):
                state = "not_saved"
        options.append((item, {"ref": item.item_ref, "label": label, "state": state}))
    return options


def has_assay_molecule(view):
    """The original activity already binds the reader to this molecule capture."""
    context = view.context
    return (
        context.get("adapter") == "molecule_activity_context_links@1"
        and context.get("activity_context") == "assay_context"
        and view.outcome["status"] == "ok"
        and bool(context.get("molecule_card_ref"))
        and context.get("card_ref") == context["molecule_card_ref"]
    )


def orientation(view):
    # The bounded native orientation helper avoids copying whole function or
    # definition bodies solely to render their short preview.
    from sabueso.core.card_orientation_v1 import reading

    data = reading(view, source_limit=4, copy_values=False)
    if data is None:
        return None
    return {
        "rule": data["rule"],
        "profile": data["profile"],
        "fields": [
            {
                "path": field["path"],
                "label": field["label"],
                "state": field["state"],
                "can_open": field["field_location"] is not None,
                "text": preview(field["value"], TEXT_LIMIT),
                "support_state": field["support"]["state"],
                "sources": [
                    {
                        "state": source["state"],
                        "text": f"{preview(source['source'].get('name'), 60)} [{preview(source['source'].get('version'), 60)}]"
                        if isinstance(source["source"], dict)
                        else "Source descriptor not retained",
                    }
                    for source in field["support"]["sources"]
                ],
            }
            for field in data["fields"]
        ],
    }


def relationship_graph(items):
    """Only original relationship endpoints; no name, hierarchy or identity join."""
    edges = []
    for item in items:
        if item.kind != "relationship":
            continue
        cells = item.cells
        if not {"subject_ref", "predicate", "object_ref"} <= set(cells):
            continue
        values = {
            name: cells[name].value
            for name in ("subject_ref", "predicate", "object_ref")
        }
        if not all(isinstance(value, str) and value for value in values.values()):
            continue
        edges.append({"item_ref": item.item_ref, **values})
    return (
        {
            "rule": "retained_relationship_graph@1",
            "edges": edges,
            "scope": "Current page of retained relationship records; inspect original support and derivations",
        }
        if edges
        else None
    )


def text_kind(view):
    location = view._selection._target.get("location", {})
    if view.explorer is not None:
        _, location = view.explorer.access._resolve(location)
    segments = location.get("segments", [])
    return (
        "sequence"
        if (
            location.get("kind") == "card"
            and segments
            == [
                {"type": "Key", "value": key}
                for key in ("sections", "sequence", "primary", "value")
            ]
            and view.explorer is not None
            and view.explorer.profile == "protein"
        )
        else "text"
    )
