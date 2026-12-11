"""Portable exploration with verified captures and inert historical reading."""

from __future__ import annotations

import json
import os
import secrets
import tempfile
from copy import Error as CopyError
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from types import MappingProxyType

from sabueso._private.argdigest import arg_digest

from . import exploration_transport as transport
from .card_access import AccessSelection, CardAccess, _Entry, _handle
from .card_capture import _RECORD_STORES, _Capture
from .card_exploration import CardExplorer, CardItem, CardView, Cell
from .errors import ArgumentError, StorageError
from .snapshot import SNAPSHOT_ID, canonical_json, digest, parse_ref, snapshot_id

FORMAT = "sabueso.card_exploration@1"
VERIFIER = "literal_exploration_binding@1"
MOLECULE_FORMATS = (
    "sabueso.card_exploration@21",
    "sabueso.card_exploration@23",
    "sabueso.card_exploration@25",
    "sabueso.card_exploration@27",
    "sabueso.card_exploration@29",
    "sabueso.card_exploration@31",
    "sabueso.card_exploration@33",
    "sabueso.card_exploration@35",
)
_FLAGS = (
    "title",
    "_route_catalog",
    "_question_catalog",
    "_field_panel",
    "_record_panel",
    "_link_panel",
    "_context_override",
    "_context_only",
    "_request",
    "_status",
    "_reason",
    "presentation",
    "_focus",
    "_display_request",
    "_machine_ref",
)


def _require(condition, message):
    if not condition:
        raise StorageError(message)


def operation_key(item):
    return canonical_json([item._view._explorer.access._focal_key, item.item_ref])


def admitted_selection(selection):
    if selection._scientific is not None:
        return selection._scientific.wire.get("context", {}).get("adapter") in (
            "structure_exploration@1",
            "ligand_site_exploration@1",
            "quaternary_exploration@1",
            "assembly_generation_exploration@1",
            "assembly_generation_exploration@2",
            "chemical_classification_exploration@1",
            "bioactivity_exploration@1",
            "literature_exploration@1",
            "molecule_activity_context_exploration@1",
            "clinical_exploration@1",
            "disease_association_exploration@1",
            "variant_tissue_context_exploration@1",
            "sequence_change_exploration@1",
            "protein_context_exploration@1",
            "protein_knowledge_comparison_exploration@1",
        )
    try:
        node, location = selection._access._resolve(selection._target["location"])
        if location["kind"] == "result":
            original = selection._access._objects[location["result_ref"]]
            if isinstance(original, dict) and original.get("rule") in (
                "assembly_generation_links@1",
                "assembly_generation_links@2",
                "assembly_generation_links@3",
                "assembly_component_list_links@1",
                "assembly_component_detail_links@1",
            ):
                return True
            if location["result_ref"] not in selection._access._metadata_refs:
                return selection._access._objects[location["result_ref"]].get(
                    "context", {}
                ).get("adapter") in (
                    "structure_exploration@1",
                    "ligand_site_exploration@1",
                    "quaternary_exploration@1",
                    "assembly_generation_exploration@1",
                    "assembly_generation_exploration@2",
                    "chemical_classification_exploration@1",
                    "bioactivity_exploration@1",
                    "literature_exploration@1",
                    "molecule_activity_context_exploration@1",
                    "clinical_exploration@1",
                    "disease_association_exploration@1",
                    "variant_tissue_context_exploration@1",
                    "sequence_change_exploration@1",
                    "protein_context_exploration@1",
                    "protein_knowledge_comparison_exploration@1",
                )
            node = selection._access._objects[location["result_ref"]]
            if isinstance(node, dict):
                if node.get("question") == "region_coverage":
                    return True
                rule = node.get("rule")
                rule = rule.get("rule", "") if isinstance(rule, dict) else rule
                if node.get(
                    "adapter"
                ) == "knowledge_coverage_exploration@1" or rule in (
                    "knowledge_state@5",
                    "knowledge_state_explanation@2",
                    "structure_inventory_explanation@1",
                    "structure_inventory_explanation@2",
                    "structure_inventory_explanation@3",
                    "structure_inventory_explanation@4",
                ):
                    return True
                if isinstance(rule, str) and rule.startswith(
                    (
                        "knowledge_state@",
                        "knowledge_state_explanation@",
                        "structure_inventory_explanation@",
                    )
                ):
                    return False
    except (ArgumentError, KeyError):
        return False
    return True


def can_save_selection(selection):
    if not admitted_selection(selection):
        return False
    if selection._access.mode == "saved":
        session = selection._access._exploration_session
        if session is None:
            return False
        from .card_exploration_molecule_activity import is_result

        if session.get("format") in MOLECULE_FORMATS and is_result(
            selection._scientific
        ):
            from .card_molecule_activity_operations_v1 import saved_machine_view

            view = saved_machine_view(selection)
            return view is not None and can_save(view)
        for entry in selection._entries:
            ref = _handle(
                "XI_", {"result_ref": selection.result_ref, "location": entry.location}
            )
            key = canonical_json([selection._access._focal_key, ref])
            if any(key not in session[kind] for kind in ("explanations", "links")):
                return False
    return True


def admitted_view(view):
    seen = set()
    while view is not None and id(view) not in seen:
        seen.add(id(view))
        if not admitted_selection(view._selection):
            return False
        view = view._origin
    return True


def required_views(root):
    pending, seen = [root], set()
    while pending:
        view = pending.pop()
        if view is None or id(view) in seen:
            continue
        seen.add(id(view))
        yield view
        pending.extend([view._origin, view._explorer._origin])


def can_save(view):
    if not admitted_view(view):
        return False
    if view._explorer.mode == "saved":
        for retained in required_views(view):
            from .card_exploration_molecule_activity import is_view

            if retained._explorer._session.get(
                "format"
            ) in MOLECULE_FORMATS and is_view(retained):
                from .card_molecule_activity_operations_v1 import has_support_closure

                if not has_support_closure(retained):
                    return False
                continue
            for entry in retained._selection._entries:
                key = operation_key(CardItem(retained, entry))
                if any(
                    key not in view._explorer._session[kind]
                    for kind in ("explanations", "links")
                ):
                    return False
    return True


def _cell_record(item, column, cell):
    # Cell construction already captured its support. This transient serializer/
    # verifier record only reads it; public Cell.support stays a defensive copy.
    # Keep the independent value copy, including the quantity conversion boundary.
    detached = (
        {
            "value": cell.value,
            "state": cell.state,
            "reason": cell.reason,
            "support": list(cell._support),
        }
        if type(cell) is Cell
        else cell.to_dict()
    )
    value = detached["value"]
    context = None
    if (
        isinstance(item._entry.value, dict)
        and "unit" in item._entry.value
        and "value" in item._entry.value
    ):
        location = item.payload_location
        context = item._view._explorer.access._quantity_context(
            {
                **location,
                "segments": [*location["segments"], {"type": "Key", "value": "value"}],
            }
        )
    if (
        column == "resolution"
        and item._view._selection._scientific is not None
        and value is not None
    ):
        context = {
            "field": "relationships.has_structure.resolution",
            "record": {"manifest": {"unit": "angstrom"}},
        }
    if (
        column == "measurement"
        and item._view._selection._scientific is not None
        and item._view._selection._scientific.wire.get("context", {}).get("adapter")
        in ("bioactivity_exploration@1", "molecule_activity_context_exploration@1")
        and value is not None
    ):
        from .card_bioactivity_selection_v1 import QUANTITY_FIELD

        node = item._view._selection._scientific.value(item._entry.key, column)
        context = {
            "field": QUANTITY_FIELD,
            "record": {"manifest": {"unit": node["unit"]}},
        }
    if (
        column in ("value", "resolution", "measurement")
        and context is not None
        and value is not None
    ):
        # Only an existing declared literal codec can establish a quantity binding.
        import pyunitwizard as puw
        from pyunitwizard import QuantityRecord

        try:
            puw.get_unit(value)
        except (TypeError, ValueError, AttributeError):
            context = None
        if context is not None:
            record = QuantityRecord.from_quantity(
                value,
                field=context["field"],
                unit=context["record"]["manifest"]["unit"],
            ).to_dict()
            return {
                **detached,
                "value": record,
                "encoding": "quantity_record",
                "field": context["field"],
                "unit": context["record"]["manifest"]["unit"],
            }
    return {**detached, "encoding": "json"}


def _cell(record):
    value = deepcopy(record["value"])
    if record["encoding"] == "quantity_record":
        from pyunitwizard import QuantityRecord

        value = QuantityRecord.from_dict(value).to_quantity(
            field=record["field"], unit=record["unit"]
        )
    else:
        _require(record["encoding"] == "json", "Unknown saved cell encoding.")
    return Cell(value, record["state"], record["reason"], tuple(record["support"]))


class _SavedItem(CardItem):
    @property
    def _record(self):
        return self._view._saved_state["items"][self.item_ref]

    @property
    def label(self):
        return self._record["label"]

    @property
    def kind(self):
        return self._record["kind"]

    @property
    def support(self):
        return deepcopy(self._record["support"])

    @property
    def cells(self):
        return MappingProxyType(
            {key: _cell(value) for key, value in self._record["cells"].items()}
        )


def _freeze_view(view, ids):
    from .card_exploration_science import _encode_view_payload, _encoding

    _require(
        all(
            origin is None or id(origin) in ids
            for origin in (view._origin, view._explorer._origin)
        ),
        "An originating view is outside this captured exploration session; its context cannot be discarded when saving.",
    )
    items = {}
    for entry in view._selection._entries:
        item = view._item(entry)
        support = item.support
        cells = item._cells(tuple(support)) if type(item) is CardItem else item.cells
        items[item.item_ref] = {
            "label": item.label,
            "kind": item.kind,
            "support": support,
            "cells": {
                key: _cell_record(item, key, cell) for key, cell in cells.items()
            },
        }
    selection = view._selection
    flags = {name: deepcopy(getattr(view, name)) for name in _FLAGS}
    if view._component_navigation is not None:
        flags["_component_navigation"] = deepcopy(view._component_navigation)
    if (
        selection._scientific is not None
        and view._display_request
        and view._display_request.get("column") == "resolution"
        and view._display_request.get("operation") == "filter"
    ):
        from pyunitwizard import QuantityRecord

        flags["_display_request"]["equals"] = QuantityRecord.from_quantity(
            view._display_request["equals"],
            field="relationships.has_structure.resolution",
            unit="angstrom",
        ).to_dict()
        flags["_display_request"]["equals_encoding"] = "quantity_record"
    from .card_exploration_chemical import is_result as is_chemical_result

    chemical = is_chemical_result(selection._scientific)
    bioactivity = (
        selection._scientific is not None
        and selection._scientific.wire.get("context", {}).get("adapter")
        == "bioactivity_exploration@1"
    )
    operation = flags["_display_request"]
    if (
        bioactivity
        and isinstance(operation, dict)
        and operation.get("operation") == "filter"
        and operation.get("column") == "measurement"
        and operation.get("equals") is not None
    ):
        from pyunitwizard import QuantityRecord

        from .card_bioactivity_selection_v1 import QUANTITY_FIELD, quantity_node
        from .quantities import to_quantity

        node = quantity_node(operation["equals"])
        operation.update(
            equals=QuantityRecord.from_quantity(
                to_quantity(node), field=QUANTITY_FIELD, unit=node["unit"]
            ).to_dict(),
            equals_encoding="quantity_record",
            equals_field=QUANTITY_FIELD,
            equals_unit=node["unit"],
        )
    literature = (
        selection._scientific is not None
        and selection._scientific.wire.get("context", {}).get("adapter")
        == "literature_exploration@1"
    )
    molecule = (
        selection._scientific is not None
        and selection._scientific.wire.get("context", {}).get("adapter")
        == "molecule_activity_context_exploration@1"
    )
    original_json = (
        chemical
        or bioactivity
        or literature
        or molecule
        or (
            selection._scientific is not None
            and selection._scientific.wire.get("context", {}).get("adapter")
            == "clinical_exploration@1"
        )
        or (
            selection._scientific is not None
            and selection._scientific.wire.get("context", {}).get("adapter")
            == "disease_association_exploration@1"
        )
        or (
            selection._scientific is not None
            and selection._scientific.wire.get("context", {}).get("adapter")
            == "variant_tissue_context_exploration@1"
        )
        or (
            selection._scientific is not None
            and selection._scientific.wire.get("context", {}).get("adapter")
            in (
                "sequence_change_exploration@1",
                "protein_context_exploration@1",
                "protein_knowledge_comparison_exploration@1",
            )
        )
        or view.context.get("adapter") == "variant_context_links@1"
        or view.context.get("adapter") == "disease_association_context_links@1"
        or view.context.get("adapter") == "clinical_context_links@1"
        or view.context.get("adapter") == "molecule_activity_context_links@1"
    )
    encoding = "json" if original_json else _encoding(view)
    native = view.native_payload if original_json else _encode_view_payload(view)
    record = {
        "view_ref": view.view_ref,
        "focal": view._explorer.access._focal_key,
        "origin": ids[id(view._origin)] if view._origin is not None else None,
        "explorer_origin": ids[id(view._explorer._origin)]
        if view._explorer._origin is not None
        else None,
        "flags": flags,
        "selection": {
            "result_ref": selection.result_ref,
            "selection_ref": selection.selection_ref,
            "entries": [
                {
                    "location": entry.location,
                    "key": entry.key,
                    "value": entry.value,
                    "ordinal": entry.ordinal,
                }
                for entry in selection._entries
            ],
            "context_location": selection._context_location,
            "target": selection._target,
            "operation": selection._operation,
            "slice": selection._slice,
            "fields": list(selection._fields),
            "outcome_override": selection._outcome_override,
        },
        "selected": [CardItem(view, entry).item_ref for entry in view._selected],
        "state": {
            "items": items,
            "context": view.context,
            "schema": view.schema,
            "coverage": view.coverage,
        },
        "native_payload": native,
    }
    if view._selection._scientific is not None:
        record["selection"]["scientific_result_ref"] = (
            view._selection._scientific.result_ref
        )
    if encoding != "json":
        record["native_encoding"] = encoding
    return record


def _objects_for(access, records):
    """Retain the referenced metadata closure, never unrelated scientific results."""
    objects, lookups = {}, {}

    def walk(value):
        if isinstance(value, dict):
            if value.get("format") == "card_access_location@1":
                if value.get("kind") == "lookup":
                    key = value.get("location_ref")
                    if key in access._locations and key not in lookups:
                        lookups[key] = access._locations[key]
                        walk(lookups[key])
                elif value.get("kind") == "result":
                    key = value.get("result_ref")
                    if key in access._objects and key not in objects:
                        obj = access._objects[key]
                        _require(
                            key
                            == _handle(
                                "XR_", {"adapter": "literal_metadata@1", "value": obj}
                            )
                            or (
                                isinstance(obj, dict)
                                and obj.get("context", {}).get("adapter")
                                in (
                                    "structure_exploration@1",
                                    "ligand_site_exploration@1",
                                    "quaternary_exploration@1",
                                    "assembly_generation_exploration@1",
                                    "assembly_generation_exploration@2",
                                    "chemical_classification_exploration@1",
                                    "bioactivity_exploration@1",
                                    "literature_exploration@1",
                                    "molecule_activity_context_exploration@1",
                                    "clinical_exploration@1",
                                    "disease_association_exploration@1",
                                    "variant_tissue_context_exploration@1",
                                    "sequence_change_exploration@1",
                                    "protein_context_exploration@1",
                                    "protein_knowledge_comparison_exploration@1",
                                )
                            ),
                            "This view needs a scientific result whose historical verifier is not yet supported.",
                        )
                        objects[key] = obj
                        walk(obj)
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(records)
    return deepcopy(objects), deepcopy(lookups)


def _retain_machine_views(root):
    """Retain executed scientific requests, preserving actual access instances."""
    session = root._explorer._session
    accesses, existing = {}, set()
    for view in list(session["views"].values()):
        for access in (view._explorer.access, view._selection._access):
            accesses[id(access)] = access
        existing.add((id(view._selection._access), view._selection.selection_ref))
    added = False
    for access in accesses.values():
        for selection in list(access._selections.values()):
            key = (id(access), selection.selection_ref)
            if (
                selection._scientific is None
                or not selection._operation.startswith("select:")
                or key in existing
                or not admitted_selection(selection)
            ):
                continue
            _machine_view(selection, session)
            existing.add(key)
            added = True
    return added


def _prepare(root, *, _navigation_refs=None):
    _require(
        admitted_view(root),
        "Saving derived structures/coverage or their originating trail requires a historical verifier not yet implemented. Save a supported literal/field view or inspect capabilities.",
    )
    _require(
        can_save(root),
        "Required saved explanation/link closure was not retained. Return to a retained view or explicitly start a new local exploration.",
    )
    session = root._explorer._session
    retained_machine_requests = False
    if root._explorer.mode == "live":
        from .card_exploration_knowledge_comparison import prepare as prepare_comparison

        prepare_comparison(root)
        from .card_exploration_sequence_change import prepare as prepare_changes

        prepare_changes(root)
        from .card_exploration_protein_context import prepare as prepare_context

        prepare_context(root)
        from .card_exploration_chemical import retain_machine_views

        retain_machine_views(root)
        from .card_exploration_bioactivity import (
            retain_machine_views as retain_bioactivity,
        )

        retain_bioactivity(root)
        from .card_exploration_literature import (
            retain_machine_views as retain_literature,
        )

        retain_literature(root)
        from .card_exploration_molecule_activity import (
            retain_machine_views as retain_molecule,
        )

        retain_molecule(root)
        from .card_exploration_clinical import prepare as prepare_clinical

        prepare_clinical(root)
        from .card_exploration_disease_association import prepare as prepare_disease

        prepare_disease(root)
        from .card_exploration_variant import prepare as prepare_variant

        prepare_variant(root)
        # Let each existing profile retain its requests with its own historical
        # transport first. The common fallback wraps only requests left uncovered.
        retained_machine_requests = _retain_machine_views(root)
    automatic = session.setdefault("automatic_support_views", set())
    from .card_knowledge_comparison_dispatch import pending as knowledge_context

    required = (
        {id(view) for view in required_views(root)}
        if knowledge_context(root._explorer.access)
        else None
    )
    primary = [
        view
        for view in list(session["views"].values())
        if admitted_view(view)
        and id(view) not in automatic
        and (required is None or id(view) in required)
    ]
    # Explicit saving prepares only support/navigation for already materialized
    # literal results. No unvisited scientific topic or recursive support tree runs.
    saved_molecule_support = (
        root._explorer.mode == "saved" and session.get("format") in MOLECULE_FORMATS
    )
    if root._explorer.mode == "live" or saved_molecule_support:
        before_support = set(session["views"])
        original_instances = (
            {id(view) for view in session["original_nodes"].values()}
            if saved_molecule_support
            else set()
        )
        seen = set()
        for view in primary:
            if id(view) in original_instances:
                continue
            from .card_exploration_clinical import is_view as is_clinical
            from .card_exploration_disease_association import is_view as is_disease
            from .card_exploration_protein_context import is_view as is_protein_context
            from .card_exploration_sequence_change import is_view as is_change
            from .card_exploration_variant import is_view as is_variant

            if (
                is_clinical(view)
                or is_disease(view)
                or is_variant(view)
                or is_change(view)
                or is_protein_context(view)
            ):
                continue
            from .card_exploration_molecule_activity import is_view as is_molecule

            if is_molecule(view):
                if saved_molecule_support:
                    from .card_molecule_activity_operations_v1 import (
                        has_support_closure,
                    )

                    _require(
                        has_support_closure(view),
                        "This molecule selection lacks its original support routes; return to a retained view or explicitly start a new local exploration.",
                    )
                # Replaying a saved operation creates another view instance.
                # Its support must reopen verified original operations, never
                # calculate science or supply an unretained selection's routes.
                for entry in view._selected:
                    item = CardItem(view, entry)
                    for operation, role in (("links", "links"), ("explain", "support")):
                        retained = [
                            candidate
                            for candidate in session["views"].values()
                            if candidate._origin is view
                            and isinstance(candidate._context_override, dict)
                            and candidate._context_override.get("activity_context")
                            == role
                            and candidate._context_override.get(
                                "molecule_activity_navigation", {}
                            ).get("source_row_key")
                            == entry.key
                        ]
                        if not retained:
                            item.related() if operation == "links" else item.explain()
                continue
            if saved_molecule_support:
                continue
            for entry in view._selection._entries:
                item = CardItem(view, entry)
                key = operation_key(item)
                if key in seen:
                    continue
                seen.add(key)
                if key not in session["explanations"]:
                    item.explain()
                if key not in session["links"]:
                    item.related()
        automatic.update(set(session["views"]) - before_support)
    eligible = [view for view in list(session["views"].values()) if admitted_view(view)]
    # Include every actual originating step, preserving different histories for
    # equal semantic view handles. Identity is never an integer display position.
    ids = {id(view): f"N{i}" for i, view in enumerate(eligible)}
    if session.get("format") in (
        "sabueso.card_exploration@27",
        "sabueso.card_exploration@29",
        "sabueso.card_exploration@31",
        "sabueso.card_exploration@33",
        "sabueso.card_exploration@35",
    ):
        original = {id(view): key for key, view in session["original_nodes"].items()}
        used = set(original.values())
        next_id = 0
        ids = {}
        for view in eligible:
            if id(view) in original:
                ids[id(view)] = original[id(view)]
                continue
            while f"N{next_id}" in used:
                next_id += 1
            ids[id(view)] = f"N{next_id}"
            used.add(ids[id(view)])
    _require(
        id(root) in ids, "The root view is not registered in its captured context."
    )
    if _navigation_refs is not None:
        # App-owned history may refer to these exact native nodes. This map is
        # returned out of band and never changes the original Card file.
        _navigation_refs.update(ids)
    records = {ids[id(view)]: _freeze_view(view, ids) for view in eligible}
    access = root._explorer.access
    objects, locations = _objects_for(access, list(records.values()))
    bundle = {
        "format": FORMAT,
        "producer": {
            "sabueso_version": __import__("sabueso").__version__,
            "verifier": VERIFIER,
            "scope": "literal fields, retained relationships and recorded context links; derived scientific persistence not supported",
        },
        "root_view_ref": root.view_ref,
        "root_navigation_ref": ids[id(root)],
        "cards": {
            key: {
                "data": capture.data,
                "snapshot_id": capture.snapshot,
                "card_ref": capture.pin,
            }
            for key, capture in access._captures.items()
        },
        "inputs": list(access._inputs),
        "objects": objects,
        "locations": locations,
        "views": records,
        "navigation": {
            kind: {
                key: ids[id(view)]
                for key, view in session[kind].items()
                if id(view) in ids
            }
            for kind in ("explanations", "links")
        },
        "capabilities": {
            "root_machine_selection_ref": root._machine_ref,
            "scientific_saved_adapters": [],
            "source_coverage": "not_evaluated_by_saved_reading",
        },
        "presentation_metadata": deepcopy(session.get("presentation_metadata", {})),
    }
    from .card_exploration_science import ADAPTERS, _scientific_metadata
    from .card_exploration_science import FORMAT as SCIENCE_FORMAT
    from .card_exploration_science import VERIFIER as SCIENCE_VERIFIER

    scientific = (
        any(
            view._selection._scientific is not None or view._record_panel == "coverage"
            for view in eligible
        )
        or any(_scientific_metadata(value) for value in objects.values())
        or any(ref not in access._metadata_refs for ref in objects)
    )
    if scientific:
        bundle["format"] = SCIENCE_FORMAT
        bundle["producer"].update(
            verifier=SCIENCE_VERIFIER,
            scope="original literal and scientific exploration; frozen historical decision consistency, no live scientific readers",
        )
        bundle["scientific_results"] = {}
        for view in eligible:
            for ref, obj in view._explorer.access._objects.items():
                if (
                    ref in objects
                    and ref not in view._explorer.access._metadata_refs
                    and isinstance(obj, dict)
                    and obj.get("context", {}).get("adapter") == ADAPTERS[0]
                ):
                    context = obj["context"]
                    focal = next(
                        key
                        for key, capture in access._captures.items()
                        if capture.pin == context["card_ref"]
                        and capture.snapshot == context["snapshot_id"]
                    )
                    bundle["scientific_results"][ref] = {"focal": focal}
        bundle["capabilities"]["scientific_saved_adapters"] = list(ADAPTERS)
        from .card_exploration_sites import ADAPTER
        from .card_exploration_sites import ADAPTERS as SITE_ADAPTERS
        from .card_exploration_sites import FORMAT as SITE_FORMAT
        from .card_exploration_sites import VERIFIER as SITE_VERIFIER

        sites = {
            ref: obj
            for ref, obj in objects.items()
            if ref not in access._metadata_refs
            and isinstance(obj, dict)
            and obj.get("context", {}).get("adapter") == ADAPTER
        }
        if sites:
            bundle["format"] = SITE_FORMAT
            bundle["producer"]["verifier"] = SITE_VERIFIER
            bundle["capabilities"]["scientific_saved_adapters"] = list(SITE_ADAPTERS)
            for ref, obj in sites.items():
                context = obj["context"]
                focal = next(
                    key
                    for key, capture in access._captures.items()
                    if capture.pin == context["card_ref"]
                    and capture.snapshot == context["snapshot_id"]
                )
                bundle["scientific_results"][ref] = {"focal": focal}
        from .card_exploration_quaternary import ADAPTER as QUAT_ADAPTER
        from .card_exploration_quaternary import ADAPTERS as QUAT_ADAPTERS
        from .card_exploration_quaternary import FORMAT as QUAT_FORMAT
        from .card_exploration_quaternary import VERIFIER as QUAT_VERIFIER

        quaternary = {
            ref: obj
            for ref, obj in objects.items()
            if ref not in access._metadata_refs
            and isinstance(obj, dict)
            and obj.get("context", {}).get("adapter") == QUAT_ADAPTER
        }
        if quaternary:
            bundle["format"] = QUAT_FORMAT
            bundle["producer"]["verifier"] = QUAT_VERIFIER
            bundle["capabilities"]["scientific_saved_adapters"] = list(QUAT_ADAPTERS)
            for ref, obj in quaternary.items():
                context = obj["context"]
                focal = next(
                    key
                    for key, capture in access._captures.items()
                    if capture.pin == context["card_ref"]
                    and capture.snapshot == context["snapshot_id"]
                )
                bundle["scientific_results"][ref] = {"focal": focal}
        from .card_exploration_assembly import register_bundle

        register_bundle(bundle, objects, access)
    from .card_structure_context_v2 import register_bundle as register_structure_links

    register_structure_links(bundle)
    from .card_exploration_assembly_v2 import register_bundle as register_nonpolymer

    register_nonpolymer(bundle, objects, access)
    from .card_assembly_component_context_v1 import (
        register_bundle as register_components,
    )

    register_components(bundle)
    from .card_model_fragment_regions_v1 import register_bundle as register_fragments

    register_fragments(bundle)
    from .card_model_fragment_regions_v2 import (
        register_bundle as register_range_aliases,
    )

    register_range_aliases(bundle)
    from .card_context_support_v1 import register_bundle as register_shared_support

    register_shared_support(bundle)
    from .card_modelcif_regions_v1 import register_bundle as register_native_models

    register_native_models(bundle)
    from .card_exploration_chemical import register_bundle as register_chemical

    register_chemical(bundle, objects, access)
    from .card_exploration_bioactivity import register_bundle as register_bioactivity

    register_bioactivity(bundle, objects, access)
    from .card_exploration_literature import register_bundle as register_literature

    register_literature(bundle, objects, access)
    from .card_exploration_molecule_activity_v2 import (
        register_bundle as register_molecule,
    )

    register_molecule(bundle, objects, access)
    from .card_exploration_clinical import register_bundle as register_clinical

    register_clinical(bundle, objects, access)
    from .card_exploration_disease_association import (
        register_bundle as register_disease,
    )

    register_disease(bundle, objects, access)
    from .card_exploration_variant import register_bundle as register_variant

    register_variant(bundle, objects, access)
    from .card_exploration_sequence_change import register_bundle as register_changes

    register_changes(bundle, objects, access)
    from .card_exploration_protein_context import register_bundle as register_context

    register_context(bundle, objects, access)
    from .card_exploration_knowledge_comparison import (
        register_bundle as register_comparison,
    )

    register_comparison(
        bundle,
        objects,
        access,
        session_format=session.get("format"),
        preserve_access_origins=retained_machine_requests,
    )
    if bundle["format"] in MOLECULE_FORMATS:
        from .card_molecule_activity_operations_v1 import register

        nodes = {ids[id(view)]: view for view in eligible}
        register(bundle, nodes)
        if bundle["format"] in (
            "sabueso.card_exploration@23",
            "sabueso.card_exploration@25",
            "sabueso.card_exploration@27",
            "sabueso.card_exploration@29",
            "sabueso.card_exploration@31",
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        ):
            from .card_exploration_molecule_activity_v2 import register_roots

            register_roots(bundle, nodes)
    if bundle["format"] in (
        "sabueso.card_exploration@31",
        "sabueso.card_exploration@33",
        "sabueso.card_exploration@35",
    ):
        if bundle["format"] in (
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        ):
            if bundle["format"] == "sabueso.card_exploration@35":
                from .card_knowledge_comparison_origins_v1 import (
                    register as register_access_origins,
                )
            else:
                from .card_protein_context_origins_v1 import (
                    register as register_access_origins,
                )
        else:
            from .card_sequence_change_origins_v1 import (
                register as register_access_origins,
            )

        register_access_origins(bundle, {ids[id(view)]: view for view in eligible})
    return bundle


def _seal(bundle):
    bundle.pop("digests", None)
    bundle.pop("bundle_digest", None)
    bundle["digests"] = {
        key: digest(canonical_json(value)) for key, value in bundle.items()
    }
    bundle["bundle_digest"] = digest(canonical_json(bundle))
    return bundle


def _prepare_bundle(
    view,
    *,
    max_decoded_bytes=transport.BYTE_LIMIT,
    max_logical_bytes=268435456,
    _navigation_refs=None,
):
    """Prepare an unverified native packet for an enclosing atomic save.

    This is not an admission surface. The publisher must independently restore
    the complete containing envelope before writing any destination bytes.
    """
    from .card_display_filter_v2 import needed, wrap
    from .card_exploration_shared_values_v1 import pack, sealed_size
    from .card_ligand_investigation_reading_v1 import envelope_format, marked_objects
    from .card_ligand_investigation_reading_v1 import wrap as wrap_investigation

    logical = (
        _prepare(view)
        if _navigation_refs is None
        else _prepare(view, _navigation_refs=_navigation_refs)
    )
    investigation_format = envelope_format(marked_objects(logical))
    pack_options = {}
    sealed_bytes = []
    if logical["format"] in (
        "sabueso.card_exploration@31",
        "sabueso.card_exploration@33",
        "sabueso.card_exploration@35",
    ):
        if logical["format"] in (
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        ):
            if logical["format"] == "sabueso.card_exploration@35":
                from .card_exploration_shared_values_v12 import pack

                pack_options["_sealed_bytes"] = sealed_bytes
            else:
                from .card_exploration_shared_values_v11 import pack
        else:
            from .card_exploration_shared_values_v10 import pack

        retained_filter = False
    elif logical["format"] == "sabueso.card_exploration@29":
        from .card_exploration_shared_values_v9 import pack

        retained_filter = False
    elif logical["format"] == "sabueso.card_exploration@27":
        from .card_exploration_shared_values_v8 import pack

        retained_filter = False
    elif logical["format"] == "sabueso.card_exploration@25":
        from .card_exploration_shared_values_v7 import pack

        retained_filter = False
    elif logical["format"] == "sabueso.card_exploration@23":
        from .card_exploration_shared_values_v6 import pack

        retained_filter = False
    elif logical["format"] == "sabueso.card_exploration@21":
        from .card_exploration_shared_values_v5 import pack

        retained_filter = False
    elif logical["format"] == "sabueso.card_exploration@19":
        from .card_exploration_shared_values_v4 import pack

        retained_filter = False
    elif logical["format"] == "sabueso.card_exploration@17":
        from .card_exploration_shared_values_v3 import pack

        retained_filter = False
    elif logical["format"] == "sabueso.card_exploration@15":
        from .card_exploration_shared_values_v2 import pack

        retained_filter = False  # @15 explicitly owns chemical and retained filters.
    else:
        retained_filter = needed(logical)
    prepared = pack(logical, max_logical_bytes, **pack_options)
    del logical  # Shared packing need not retain the expanded private view states.
    size = sealed_bytes[0] if sealed_bytes else sealed_size(prepared)
    transport._check("max_decoded_bytes", size, max_decoded_bytes)
    bundle = _seal(prepared)
    if retained_filter:
        outer = wrap(bundle)
        transport._check("max_decoded_bytes", sealed_size(outer), max_decoded_bytes)
        bundle = _seal(outer)
    if investigation_format:
        outer = wrap_investigation(bundle, investigation_format)
        transport._check("max_decoded_bytes", sealed_size(outer), max_decoded_bytes)
        bundle = _seal(outer)
    return bundle


def save_exploration(
    view,
    path,
    *,
    overwrite=False,
    compression="none",
    max_encoded_bytes=transport.BYTE_LIMIT,
    max_decoded_bytes=transport.BYTE_LIMIT,
    max_logical_bytes=268435456,
    _navigation_refs=None,
):
    if (
        not isinstance(path, (str, os.PathLike))
        or not str(path)
        or type(overwrite) is not bool
    ):
        raise ArgumentError("save requires a nonempty file path and boolean overwrite.")
    transport.compression_option(compression)
    transport.byte_budget("max_encoded_bytes", max_encoded_bytes)
    transport.byte_budget("max_decoded_bytes", max_decoded_bytes)
    transport.byte_budget("max_logical_bytes", max_logical_bytes)
    codec, backend = transport.encoder(compression)
    bundle = _prepare_bundle(
        view,
        max_decoded_bytes=max_decoded_bytes,
        max_logical_bytes=max_logical_bytes,
        _navigation_refs=_navigation_refs,
    )
    _restore(
        bundle,
        bundle["bundle_digest"],
        owned=True,
        max_logical_bytes=max_logical_bytes,
        component_limit=max_decoded_bytes,
    )
    raw = canonical_json(bundle).encode("utf-8")
    transport._check("max_decoded_bytes", len(raw), max_decoded_bytes)
    destination, temporary = Path(path), None
    try:
        fd, temporary = tempfile.mkstemp(
            dir=destination.parent, prefix=".sabueso-exploration-"
        )
        with os.fdopen(fd, "wb") as stream:
            receipt = transport.write(
                stream, raw, compression, codec, backend, max_encoded_bytes
            )
            stream.flush()
            os.fsync(stream.fileno())
        if overwrite:
            os.replace(temporary, destination)
        else:
            os.link(temporary, destination)
    except OSError as exc:
        raise StorageError(f"Cannot save exploration to {destination}: {exc}") from exc
    finally:
        if temporary is not None:
            Path(temporary).unlink(missing_ok=True)
    return {
        "path": str(destination),
        "bundle_digest": bundle["bundle_digest"],
        "root_view_ref": view.view_ref,
        "transport": receipt,
    }


def _unique(pairs):
    result = dict(pairs)
    _require(len(result) == len(pairs), "Duplicate JSON member in exploration bundle.")
    return result


@arg_digest()
def read_exploration(
    path,
    expected_digest=None,
    skip_digestion=False,
    *,
    max_encoded_bytes=transport.BYTE_LIMIT,
    max_decoded_bytes=transport.BYTE_LIMIT,
    max_window_bytes=transport.WINDOW_LIMIT,
    max_logical_bytes=268435456,
):
    """Validate original saved views without rerunning current scientific readers."""
    if not isinstance(path, (str, os.PathLike)) or not str(path):
        raise ArgumentError("path requires a nonempty file path.")
    if expected_digest is not None and (
        not isinstance(expected_digest, str)
        or not SNAPSHOT_ID.fullmatch(expected_digest)
    ):
        raise ArgumentError("expected_digest requires sha256:<64 hex> or None.")
    for name, value in (
        ("max_encoded_bytes", max_encoded_bytes),
        ("max_decoded_bytes", max_decoded_bytes),
        ("max_window_bytes", max_window_bytes),
        ("max_logical_bytes", max_logical_bytes),
    ):
        transport.byte_budget(name, value)
    try:
        with Path(path).open("rb") as stream:
            transport._check(
                "max_encoded_bytes",
                os.fstat(stream.fileno()).st_size,
                max_encoded_bytes,
            )
            raw, receipt = transport.read(
                stream,
                encoded_limit=max_encoded_bytes,
                decoded_limit=max_decoded_bytes,
                window_limit=max_window_bytes,
            )
        bundle = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
        del raw  # Original JSON bytes need not survive scientific materialization.
        view = _restore(
            bundle,
            expected_digest,
            owned=True,
            max_logical_bytes=max_logical_bytes,
            component_limit=max_decoded_bytes,
        )
        view._explorer._session["validation"]["transport"] = receipt
        return view
    except (StorageError, ArgumentError):
        raise
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        RecursionError,
    ) as exc:
        raise StorageError(f"Cannot read saved exploration: {exc}") from exc


def _access(captures, inputs, objects, locations, focal):
    access = object.__new__(CardAccess)
    access._captures, access._inputs, access._focal_key = captures, tuple(inputs), focal
    access._objects, access._locations = objects, locations
    access._metadata_refs = set(objects)
    access._exploration_session = None
    access._selections, access._cursors, access._tokens = {}, {}, {}
    access._nonce, access._mode = secrets.token_hex(16), "saved"
    access._scientific_cache, access._scientific_items = {}, {}
    access._set_coverage_location()
    return access


def _explorer(access, session):
    if access.mode == "live" and "presentation_metadata" not in session:
        from .card_context_presentation_v1 import metadata as context_metadata
        from .card_navigation_preview_v1 import metadata

        session["presentation_metadata"] = {**metadata(), **context_metadata()}
    explorer = object.__new__(CardExplorer)
    explorer._access, explorer._session = access, session
    access._exploration_session = session
    explorer._coverage_result, explorer._origin, explorer._navigation_cache = (
        None,
        None,
        {},
    )
    return explorer


def _check_capture(data):
    from .card import CARD_SCHEMA_VERSION
    from .quantities import verify
    from .schema_version import check_card_schema

    newer = check_card_schema(data.get("meta"), CARD_SCHEMA_VERSION)
    # Only named, snapshot-bound historical captures can use the old column
    # inventory. The reader checks the snapshot, Card pin and map key together
    # against the saved envelope before admitting the capture.
    verify(
        data,
        data.get("quantities"),
        pinned_original=bool(data["meta"].get("card_id")) and not newer,
    )
    snapshot = snapshot_id(data)
    card_id = data["meta"].get("card_id")
    if card_id:
        parsed = parse_ref(card_id)
        _require(
            not parsed.snapshot_id and not parsed.item_id,
            "Saved Card identity is already pinned.",
        )
    return snapshot, f"{card_id}@{snapshot}" if card_id else None


class _CaptureVerification:
    """Reuse completed Card checks during one Deck or workspace admission."""

    def __init__(self):
        self._checked = {}

    def check(self, data):
        # Snapshots intentionally omit store order and the quantities seal.
        fingerprint = digest(canonical_json(data))
        if fingerprint not in self._checked:
            result = _check_capture(data)
            if len(self._checked) < 128:
                self._checked[fingerprint] = result
        else:
            result = self._checked[fingerprint]
        return (*result, fingerprint)


def _rebind_view_registries(memo):
    """Reindex detached native view registrations after a graph copy."""
    sessions = {
        id(view._explorer._session): view._explorer._session
        for view in memo.values()
        if isinstance(view, CardView)
    }
    for session in sessions.values():
        views = session["views"]
        session["views"] = {id(view): view for view in views.values()}
        if "automatic_support_views" in session:
            session["automatic_support_views"] = {
                id(views[key])
                for key in session["automatic_support_views"]
                if key in views
            }


def _shared_graph_key(physical):
    # Only after unpack has verified all of these typed tokens and their
    # transitive record addresses. The two omitted fields select the root.
    header = physical["values"][physical["root"]["value_ref"]]["items"]
    return canonical_json(
        [
            pair
            for pair in header
            if pair[0] not in ("root_navigation_ref", "root_view_ref")
        ]
    )


def _restore_matching_graph(original, bundle, expected_digest, representation, nodes):
    from .card_exploration_verification_v35 import _verify_root_support

    memo = {}
    try:
        detached = deepcopy(original, memo)
    except (CopyError, RecursionError, TypeError):
        # The independent reader also supports graphs that cannot be copied.
        return None
    _rebind_view_registries(memo)
    namespaces = {}
    for value in memo.values():
        if isinstance(value, CardAccess):
            if value._nonce not in namespaces:
                namespaces[value._nonce] = secrets.token_hex(16)
            value._nonce = namespaces[value._nonce]
    session = detached._explorer._session
    original_nodes = session["original_nodes"]
    root = original_nodes[bundle["root_navigation_ref"]]
    _verify_root_support(bundle, root)
    _require(
        root.view_ref == bundle["root_view_ref"], "Saved root view binding differs."
    )
    session["validation"].update(representation)
    session["validation"]["independent_expected_digest"] = expected_digest is not None
    if nodes is not None:
        nodes.update(original_nodes)
    from .card_bioactivity_dispatch import remember_root_scope

    remember_root_scope(root)
    return root


def _restore(
    bundle,
    expected_digest,
    *,
    owned=False,
    max_logical_bytes=268435456,
    component_limit=67108864,
    _navigation_nodes=None,
    _result_replay=None,
    _capture_verification=None,
    _matching_shared_cards=None,
    _wire_binding=None,
):
    from ._saved_result_replay import verification as result_verification
    from .card_display_filter_v2 import FORMAT as FILTER_FORMAT
    from .card_display_filter_v2 import RULE as FILTER_RULE
    from .card_display_filter_v2 import unwrap, validate_records, verification
    from .card_exploration_shared_values_v1 import BASE_FORMATS, measure, unpack
    from .card_exploration_shared_values_v1 import FORMAT as SHARED_FORMAT
    from .card_ligand_investigation_reading_v1 import (
        ENVELOPES,
        envelope_format,
        marked_objects,
    )
    from .card_ligand_investigation_reading_v1 import unwrap as unwrap_investigation

    _require(type(owned) is bool, "Internal bundle ownership requires a boolean.")
    transport.byte_budget("max_logical_bytes", max_logical_bytes)
    _require(
        isinstance(bundle, dict) and type(bundle.get("format")) is str,
        "Unsupported exploration format.",
    )
    investigation_report = None
    if bundle["format"] in ENVELOPES:
        bundle, investigation_report = unwrap_investigation(bundle, expected_digest)
        expected_digest = bundle.get("bundle_digest")
    filter_report = None
    if isinstance(bundle, dict) and bundle.get("format") == FILTER_FORMAT:
        bundle, filter_report = unwrap(bundle, expected_digest)
        expected_digest = bundle.get("bundle_digest")
    representation = None
    replay_component = None
    graph_key = None
    if (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@16"
    ):
        from .card_exploration_shared_values_v2 import unpack

        SHARED_FORMAT = "sabueso.card_exploration@16"
    if (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@18"
    ):
        from .card_exploration_shared_values_v3 import unpack

        SHARED_FORMAT = "sabueso.card_exploration@18"
    if (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@20"
    ):
        from .card_exploration_shared_values_v4 import unpack

        SHARED_FORMAT = "sabueso.card_exploration@20"
    if (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@22"
    ):
        from .card_exploration_shared_values_v5 import unpack

        SHARED_FORMAT = "sabueso.card_exploration@22"
    if (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@24"
    ):
        from .card_exploration_shared_values_v6 import unpack

        SHARED_FORMAT = "sabueso.card_exploration@24"
    if (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@26"
    ):
        from .card_exploration_shared_values_v7 import unpack

        SHARED_FORMAT = "sabueso.card_exploration@26"
    if (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@28"
    ):
        from .card_exploration_shared_values_v8 import unpack

        SHARED_FORMAT = "sabueso.card_exploration@28"
    if (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@36"
    ):
        from .card_exploration_shared_values_v12 import unpack

        SHARED_FORMAT = "sabueso.card_exploration@36"
    if (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@34"
    ):
        from .card_exploration_shared_values_v11 import unpack

        SHARED_FORMAT = "sabueso.card_exploration@34"
    if (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@32"
    ):
        from .card_exploration_shared_values_v10 import unpack

        SHARED_FORMAT = "sabueso.card_exploration@32"
    if (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@30"
    ):
        from .card_exploration_shared_values_v9 import unpack

        SHARED_FORMAT = "sabueso.card_exploration@30"
    if isinstance(bundle, dict) and bundle.get("format") == SHARED_FORMAT:
        physical = bundle
        wire_options = (
            {"_wire_binding": _wire_binding} if _wire_binding is not None else {}
        )
        bundle, representation = unpack(
            bundle,
            expected_digest,
            limit=max_logical_bytes,
            component_limit=component_limit,
            **wire_options,
        )
        # Both formats bind the complete capture and result tokens during unpack.
        if _result_replay is not None and SHARED_FORMAT in (
            "sabueso.card_exploration@24",
            "sabueso.card_exploration@36",
        ):
            replay_component = physical
        if (
            SHARED_FORMAT == "sabueso.card_exploration@36"
            and _matching_shared_cards is not None
            and filter_report is None
            and investigation_report is None
        ):
            graph_key = _shared_graph_key(physical)
        del physical
        owned = (
            True  # Decoded containers are private, including for caller-owned packets.
        )
    elif isinstance(bundle, dict):
        measure(
            {k: v for k, v in bundle.items() if k not in ("digests", "bundle_digest")},
            max_logical_bytes,
        )
    try:
        _require(
            isinstance(bundle, dict)
            and type(bundle.get("format")) is str
            and (
                bundle["format"] in BASE_FORMATS
                or bundle["format"] == "sabueso.card_exploration@15"
                or bundle["format"] == "sabueso.card_exploration@17"
                or bundle["format"] == "sabueso.card_exploration@19"
                or bundle["format"] in MOLECULE_FORMATS
            ),
            "Unsupported exploration format.",
        )
        investigation_readings = marked_objects(bundle)
        _require(
            envelope_format(investigation_readings)
            == (investigation_report or {}).get("storage_format"),
            "Ligand investigation declarations require their original saved envelope.",
        )
        if bundle.get("format") in (
            "sabueso.card_exploration@31",
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        ):
            if bundle["format"] in (
                "sabueso.card_exploration@33",
                "sabueso.card_exploration@35",
            ):
                if bundle["format"] == "sabueso.card_exploration@35":
                    from .card_exploration_knowledge_comparison import validate_filters
                else:
                    from .card_exploration_protein_context import validate_filters
            else:
                from .card_exploration_sequence_change import validate_filters

            retained_filters = validate_filters(bundle)
        elif bundle.get("format") == "sabueso.card_exploration@29":
            from .card_exploration_variant import validate_filters

            retained_filters = validate_filters(bundle)
        elif bundle.get("format") == "sabueso.card_exploration@27":
            from .card_exploration_disease_association import validate_filters

            retained_filters = validate_filters(bundle)
        elif bundle.get("format") == "sabueso.card_exploration@25":
            from .card_exploration_clinical import validate_filters

            retained_filters = validate_filters(bundle)
        elif bundle.get("format") in MOLECULE_FORMATS:
            from .card_exploration_molecule_activity import validate_filters

            retained_filters = validate_filters(bundle)
        elif bundle.get("format") == "sabueso.card_exploration@19":
            from .card_exploration_literature import validate_filters

            retained_filters = validate_filters(bundle)
        elif bundle.get("format") == "sabueso.card_exploration@17":
            from .card_exploration_bioactivity import validate_filters

            retained_filters = validate_filters(bundle)
        elif bundle.get("format") == "sabueso.card_exploration@15":
            from .card_exploration_chemical import validate_filters

            retained_filters = validate_filters(bundle)
        else:
            validate_records(bundle, filter_report is not None)
            retained_filters = filter_report is not None
        if graph_key is not None and graph_key in _matching_shared_cards:
            view = _restore_matching_graph(
                _matching_shared_cards[graph_key],
                bundle,
                expected_digest,
                representation,
                _navigation_nodes,
            )
            if view is not None:
                return view
        with (
            verification(FILTER_RULE if retained_filters else None),
            result_verification(_result_replay, replay_component),
        ):
            view = _restore_checked(
                bundle,
                expected_digest,
                owned=owned,
                representation=representation,
                _navigation_nodes=_navigation_nodes,
                _capture_verification=_capture_verification,
                _investigation_readings=investigation_readings,
            )
        if filter_report is not None:
            view._explorer._session["validation"].update(filter_report)
        if investigation_report is not None:
            view._explorer._session["validation"].update(investigation_report)
        if graph_key is not None and not _matching_shared_cards:
            _matching_shared_cards[graph_key] = view
        return view
    except StorageError:
        raise
    except Exception as exc:
        raise StorageError(f"Saved exploration validation failed: {exc}") from exc


def _restore_checked(
    bundle,
    expected_digest,
    *,
    owned=False,
    representation=None,
    _navigation_nodes=None,
    _capture_verification=None,
    _investigation_readings=None,
):
    # Only the file decoder and fresh private serializer transfer ownership.
    # Direct internal callers keep the original defensive state-copy boundary.
    _require(type(owned) is bool, "Internal bundle ownership requires a boolean.")
    from .card_context_presentation_v1 import restored_metadata
    from .card_navigation_preview_v1 import rule as preview_rule

    if isinstance(bundle, dict):
        preview_rule(bundle.get("presentation_metadata"))
        from .card_context_presentation_v1 import validate as validate_context_policy

        validate_context_policy(bundle.get("presentation_metadata"))
    if isinstance(bundle, dict) and bundle.get("format") in (
        "sabueso.card_exploration@31",
        "sabueso.card_exploration@33",
        "sabueso.card_exploration@35",
    ):
        if bundle["format"] in (
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        ):
            if bundle["format"] == "sabueso.card_exploration@35":
                from .card_exploration_verification_v35 import (
                    verify_bundle,
                    verify_views,
                )
            else:
                from .card_exploration_verification_v33 import (
                    verify_bundle,
                    verify_views,
                )
        else:
            from .card_exploration_verification_v31 import verify_bundle, verify_views
    elif (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@29"
    ):
        from .card_exploration_verification_v29 import verify_bundle, verify_views
    elif (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@27"
    ):
        from .card_exploration_verification_v27 import verify_bundle, verify_views
    elif (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@25"
    ):
        from .card_exploration_verification_v25 import verify_bundle, verify_views
    elif (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@23"
    ):
        from .card_exploration_verification_v23 import verify_bundle, verify_views
    elif (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@21"
    ):
        from .card_exploration_verification_v21 import verify_bundle, verify_views
    elif (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@19"
    ):
        from .card_exploration_verification_v19 import verify_bundle, verify_views
    elif (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@17"
    ):
        from .card_exploration_verification_v17 import verify_bundle, verify_views
    elif (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@15"
    ):
        from .card_exploration_verification_v15 import verify_bundle, verify_views
    elif (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@12"
    ):
        from .card_exploration_verification_v12 import verify_bundle, verify_views
    elif (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@11"
    ):
        from .card_exploration_verification_v11 import verify_bundle, verify_views
    elif (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@10"
    ):
        from .card_exploration_verification_v10 import verify_bundle, verify_views
    elif (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@9"
    ):
        from .card_exploration_verification_v9 import verify_bundle, verify_views
    elif (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@8"
    ):
        from .card_exploration_verification_v8 import verify_bundle, verify_views
    elif (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@7"
    ):
        from .card_exploration_verification_v7 import verify_bundle, verify_views
    elif (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@6"
    ):
        from .card_exploration_verification_v6 import verify_bundle, verify_views
    elif (
        isinstance(bundle, dict)
        and bundle.get("format") == "sabueso.card_exploration@5"
    ):
        from .card_exploration_verification_v5 import verify_bundle, verify_views
    else:
        from .card_exploration_verification import verify_bundle, verify_views

    if representation is None:
        verify_bundle(bundle, expected_digest)
    elif bundle["format"] == "sabueso.card_exploration@35":
        from .card_exploration_shared_values_v12 import verify_header

        verify_header(bundle)
    elif bundle["format"] == "sabueso.card_exploration@23":
        from .card_exploration_shared_values_v6 import verify_header

        verify_header(bundle)
    else:
        from .card_exploration_shared_values_v1 import verify_header

        if bundle["format"] in (
            "sabueso.card_exploration@31",
            "sabueso.card_exploration@33",
        ):
            if bundle["format"] == "sabueso.card_exploration@33":
                from .card_exploration_shared_values_v11 import verify_header
            else:
                from .card_exploration_shared_values_v10 import verify_header
        elif bundle["format"] == "sabueso.card_exploration@29":
            from .card_exploration_shared_values_v9 import verify_header
        elif bundle["format"] == "sabueso.card_exploration@27":
            from .card_exploration_shared_values_v8 import verify_header
        elif bundle["format"] == "sabueso.card_exploration@25":
            from .card_exploration_shared_values_v7 import verify_header
        elif bundle["format"] == "sabueso.card_exploration@21":
            from .card_exploration_shared_values_v5 import verify_header
        elif bundle["format"] == "sabueso.card_exploration@19":
            from .card_exploration_shared_values_v4 import verify_header
        elif bundle["format"] == "sabueso.card_exploration@17":
            from .card_exploration_shared_values_v3 import verify_header

        verify_header(bundle, verify_bundle)
    captures = {}
    for key, record in bundle["cards"].items():
        data = record["data"]
        if _capture_verification is None:
            snapshot, pin = _check_capture(data)
            ordered_digest = None
        else:
            snapshot, pin, ordered_digest = _capture_verification.check(data)
        _require(
            record["snapshot_id"] == snapshot
            and record["card_ref"] == pin
            and key == (pin or snapshot),
            "Saved Card snapshot binding differs.",
        )
        positions = {}
        for store in _RECORD_STORES:
            ids = [row["id"] for row in data[store]]
            _require(
                all(isinstance(ref, str) and ref for ref in ids)
                and len(ids) == len(set(ids)),
                "Saved store has invalid/duplicate identities.",
            )
            positions[store] = {ref: index for index, ref in enumerate(ids)}
        captures[key] = _Capture(
            deepcopy(data), snapshot, pin, positions, ordered_digest
        )
    _require(
        bool(bundle["inputs"]) and all(key in captures for key in bundle["inputs"]),
        "Saved inputs do not bind captured Cards.",
    )
    # _capture_cards retains first-input occurrence order. JSON object key
    # order is not that provenance: canonical encoding sorts the Card keys.
    # Restore the existing capture-factory order before independent predicates
    # inspect the pool, without changing any scientific wire or verifier.
    captures = {
        key: captures[key] for key in dict.fromkeys([*bundle["inputs"], *captures])
    }
    session = {
        "format": bundle["format"],
        "views": {},
        "explanations": {},
        "links": {},
        "presentation_metadata": restored_metadata(
            bundle["presentation_metadata"], bundle.get("producer")
        ),
    }
    if bundle["format"] in MOLECULE_FORMATS:
        session["molecule_activity_operations"] = deepcopy(
            bundle["molecule_activity_operations"]
        )
    from .card_exploration_science import (
        _bind_coverage,
        _decode,
        _restore_result,
        _verify_objects,
    )

    accesses = {
        key: _access(
            captures,
            bundle["inputs"],
            deepcopy(bundle["objects"]),
            deepcopy(bundle["locations"]),
            key,
        )
        for key in captures
    }
    nodes, scientific_results = {}, {}
    for ref, record in bundle.get("scientific_results", {}).items():
        _require(
            record["focal"] in accesses and ref in bundle["objects"],
            "Missing scientific capture/result.",
        )
        wire = accesses[record["focal"]]._objects[ref]
        adapter = wire.get("context", {}).get("adapter")
        if adapter == "protein_knowledge_comparison_exploration@1":
            from .card_knowledge_comparison_history_v1 import restore_result

            _require(
                bundle["format"] == "sabueso.card_exploration@35",
                "Knowledge comparisons require original format35.",
            )
            scientific_results[ref] = restore_result(ref, wire)
        elif adapter == "protein_context_exploration@1":
            from .card_protein_context_history_v1 import restore_result

            _require(
                bundle["format"]
                in ("sabueso.card_exploration@33", "sabueso.card_exploration@35"),
                "Protein-context results require explicit format33.",
            )
            scientific_results[ref] = restore_result(ref, wire)
        elif adapter == "sequence_change_exploration@1":
            from .card_sequence_change_history_v1 import restore_result

            _require(
                bundle["format"]
                in (
                    "sabueso.card_exploration@31",
                    "sabueso.card_exploration@33",
                    "sabueso.card_exploration@35",
                ),
                "Sequence-change results require explicit format @31.",
            )
            scientific_results[ref] = restore_result(ref, wire)
        elif adapter == "variant_tissue_context_exploration@1":
            from .card_variant_history_v1 import restore_result

            _require(
                bundle["format"]
                in (
                    "sabueso.card_exploration@29",
                    "sabueso.card_exploration@31",
                    "sabueso.card_exploration@33",
                    "sabueso.card_exploration@35",
                ),
                "Variant results require explicit original format @29.",
            )
            scientific_results[ref] = restore_result(ref, wire)
        elif adapter == "disease_association_exploration@1":
            from .card_disease_association_history_v1 import restore_result

            _require(
                bundle["format"]
                in (
                    "sabueso.card_exploration@27",
                    "sabueso.card_exploration@29",
                    "sabueso.card_exploration@31",
                    "sabueso.card_exploration@33",
                    "sabueso.card_exploration@35",
                ),
                "Disease associations require explicit original format @27.",
            )
            scientific_results[ref] = restore_result(ref, wire)
        elif adapter == "clinical_exploration@1":
            from .card_clinical_history_v1 import restore_result

            _require(
                bundle["format"]
                in (
                    "sabueso.card_exploration@25",
                    "sabueso.card_exploration@27",
                    "sabueso.card_exploration@29",
                    "sabueso.card_exploration@31",
                    "sabueso.card_exploration@33",
                    "sabueso.card_exploration@35",
                ),
                "Clinical results require explicit original format @25.",
            )
            scientific_results[ref] = restore_result(ref, wire)
        elif adapter == "molecule_activity_context_exploration@1":
            _require(
                bundle["format"] in MOLECULE_FORMATS,
                "Molecule results require explicit original format @21 or @23.",
            )
            from .card_exploration_molecule_activity import retained_result

            scientific_results[ref] = retained_result(
                accesses[record["focal"]], ref, bundle
            )
        elif adapter == "literature_exploration@1":
            from .card_literature_history_v1 import restore_result

            _require(
                bundle["format"]
                in (
                    "sabueso.card_exploration@19",
                    "sabueso.card_exploration@21",
                    "sabueso.card_exploration@23",
                    "sabueso.card_exploration@25",
                    "sabueso.card_exploration@27",
                    "sabueso.card_exploration@29",
                    "sabueso.card_exploration@31",
                    "sabueso.card_exploration@33",
                    "sabueso.card_exploration@35",
                ),
                "Literature results require explicit format @19.",
            )
            scientific_results[ref] = restore_result(ref, wire)
        elif adapter == "bioactivity_exploration@1":
            if bundle["format"] in (
                "sabueso.card_exploration@19",
                "sabueso.card_exploration@21",
                "sabueso.card_exploration@23",
                "sabueso.card_exploration@25",
                "sabueso.card_exploration@27",
                "sabueso.card_exploration@29",
                "sabueso.card_exploration@31",
                "sabueso.card_exploration@33",
                "sabueso.card_exploration@35",
            ):
                from .card_bioactivity_history_v2 import restore_result
            else:
                from .card_bioactivity_history_v1 import restore_result

            _require(
                bundle["format"]
                in (
                    "sabueso.card_exploration@17",
                    "sabueso.card_exploration@19",
                    "sabueso.card_exploration@21",
                    "sabueso.card_exploration@23",
                    "sabueso.card_exploration@25",
                    "sabueso.card_exploration@27",
                    "sabueso.card_exploration@29",
                    "sabueso.card_exploration@31",
                    "sabueso.card_exploration@33",
                    "sabueso.card_exploration@35",
                ),
                "Bioactivity results require explicit format @17 or @19.",
            )
            scientific_results[ref] = restore_result(ref, wire)
        elif adapter == "chemical_classification_exploration@1":
            from .card_chemical_history_v1 import restore_result

            _require(
                bundle["format"]
                in (
                    "sabueso.card_exploration@15",
                    "sabueso.card_exploration@17",
                    "sabueso.card_exploration@19",
                    "sabueso.card_exploration@21",
                    "sabueso.card_exploration@23",
                    "sabueso.card_exploration@25",
                    "sabueso.card_exploration@27",
                    "sabueso.card_exploration@29",
                    "sabueso.card_exploration@31",
                    "sabueso.card_exploration@33",
                    "sabueso.card_exploration@35",
                ),
                "Chemical results require explicit format @15, @17 or @19.",
            )
            scientific_results[ref] = restore_result(ref, wire)
        elif adapter in (
            "assembly_generation_exploration@1",
            "assembly_generation_exploration@2",
            "chemical_classification_exploration@1",
            "bioactivity_exploration@1",
            "literature_exploration@1",
            "molecule_activity_context_exploration@1",
            "clinical_exploration@1",
            "disease_association_exploration@1",
            "variant_tissue_context_exploration@1",
            "sequence_change_exploration@1",
            "protein_context_exploration@1",
            "protein_knowledge_comparison_exploration@1",
        ):
            if adapter == "assembly_generation_exploration@2":
                from .card_assembly_history_v2 import restore_result

                _require(
                    bundle["format"]
                    in (
                        "sabueso.card_exploration@7",
                        "sabueso.card_exploration@8",
                        "sabueso.card_exploration@9",
                        "sabueso.card_exploration@10",
                        "sabueso.card_exploration@11",
                        "sabueso.card_exploration@12",
                        "sabueso.card_exploration@15",
                        "sabueso.card_exploration@17",
                        "sabueso.card_exploration@19",
                        "sabueso.card_exploration@21",
                        "sabueso.card_exploration@23",
                        "sabueso.card_exploration@25",
                        "sabueso.card_exploration@27",
                        "sabueso.card_exploration@29",
                        "sabueso.card_exploration@31",
                        "sabueso.card_exploration@33",
                        "sabueso.card_exploration@35",
                    ),
                    "Nonpolymer assembly results require original format @7, @8, @9, @10 or @11 or @12.",
                )
            else:
                from .card_assembly_history_v1 import restore_result

                _require(
                    bundle["format"]
                    in (
                        "sabueso.card_exploration@5",
                        "sabueso.card_exploration@6",
                        "sabueso.card_exploration@7",
                        "sabueso.card_exploration@8",
                        "sabueso.card_exploration@9",
                        "sabueso.card_exploration@10",
                        "sabueso.card_exploration@11",
                        "sabueso.card_exploration@12",
                        "sabueso.card_exploration@15",
                        "sabueso.card_exploration@17",
                        "sabueso.card_exploration@19",
                        "sabueso.card_exploration@21",
                        "sabueso.card_exploration@23",
                        "sabueso.card_exploration@25",
                        "sabueso.card_exploration@27",
                        "sabueso.card_exploration@29",
                        "sabueso.card_exploration@31",
                        "sabueso.card_exploration@33",
                        "sabueso.card_exploration@35",
                    ),
                    "Assembly results require original format @5, @6, @7, @8, @9, @10 or @11 or @12.",
                )
            scientific_results[ref] = restore_result(ref, wire)
        else:
            scientific_results[ref] = _restore_result(ref, wire)
    for access in accesses.values():
        access._metadata_refs -= set(scientific_results)
    if "scientific_results" in bundle:
        from .card_exploration_sites import FORMAT as SITE_FORMAT
        from .card_exploration_sites import verify_objects

        if bundle["format"] in (
            "sabueso.card_exploration@31",
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        ):
            if bundle["format"] in (
                "sabueso.card_exploration@33",
                "sabueso.card_exploration@35",
            ):
                if bundle["format"] == "sabueso.card_exploration@35":
                    from .card_exploration_knowledge_comparison import verify_objects
                else:
                    from .card_exploration_protein_context import verify_objects
            else:
                from .card_exploration_sequence_change import verify_objects

            verify_objects(bundle, accesses)
        elif bundle["format"] == "sabueso.card_exploration@29":
            from .card_exploration_variant import verify_objects

            verify_objects(bundle, accesses)
        elif bundle["format"] == "sabueso.card_exploration@27":
            from .card_exploration_disease_association import verify_objects

            verify_objects(bundle, accesses)
        elif bundle["format"] == "sabueso.card_exploration@25":
            from .card_exploration_clinical import verify_objects

            verify_objects(bundle, accesses)
        elif bundle["format"] in MOLECULE_FORMATS:
            from .card_exploration_molecule_activity import verify_objects

            verify_objects(bundle, accesses)
        elif bundle["format"] == "sabueso.card_exploration@19":
            from .card_exploration_literature import verify_objects

            verify_objects(bundle, accesses)
        elif bundle["format"] == "sabueso.card_exploration@17":
            from .card_exploration_bioactivity import verify_objects

            verify_objects(bundle, accesses)
        elif bundle["format"] == "sabueso.card_exploration@15":
            from .card_exploration_chemical import verify_objects

            verify_objects(bundle, accesses)
        elif bundle["format"] in (
            "sabueso.card_exploration@7",
            "sabueso.card_exploration@8",
            "sabueso.card_exploration@9",
            "sabueso.card_exploration@10",
            "sabueso.card_exploration@11",
            "sabueso.card_exploration@12",
            "sabueso.card_exploration@15",
            "sabueso.card_exploration@17",
            "sabueso.card_exploration@19",
            "sabueso.card_exploration@21",
            "sabueso.card_exploration@23",
            "sabueso.card_exploration@25",
            "sabueso.card_exploration@27",
            "sabueso.card_exploration@29",
            "sabueso.card_exploration@31",
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        ):
            from .card_exploration_assembly_v2 import (
                verify_objects as verify_nonpolymer_objects,
            )

            verify_nonpolymer_objects(bundle, accesses)
        elif bundle["format"] in (
            "sabueso.card_exploration@5",
            "sabueso.card_exploration@6",
        ):
            from .card_exploration_assembly import (
                verify_objects as verify_assembly_objects,
            )

            verify_assembly_objects(bundle, accesses)
        elif bundle["format"] == "sabueso.card_exploration@4":
            from .card_exploration_quaternary import (
                verify_objects as verify_quaternary_objects,
            )

            verify_quaternary_objects(bundle, accesses)
        elif bundle["format"] == SITE_FORMAT:
            verify_objects(bundle, accesses)
        else:
            _verify_objects(bundle, accesses)

    if _investigation_readings:
        from .card_ligand_investigation_reading_v1 import verify_objects as verify_flags

        verify_flags(bundle, accesses, _investigation_readings)

    # Register original verified quaternary members even for human-only bundles.
    # The object exposed here is the retained wire, never verifier-created values.
    for ref, result in scientific_results.items():
        if result.wire["context"]["adapter"] in (
            "quaternary_exploration@1",
            "assembly_generation_exploration@1",
            "assembly_generation_exploration@2",
            "chemical_classification_exploration@1",
            "bioactivity_exploration@1",
            "literature_exploration@1",
            "molecule_activity_context_exploration@1",
            "clinical_exploration@1",
            "disease_association_exploration@1",
            "variant_tissue_context_exploration@1",
            "sequence_change_exploration@1",
            "protein_context_exploration@1",
            "protein_knowledge_comparison_exploration@1",
        ):
            access = accesses[bundle["scientific_results"][ref]["focal"]]
            for entry in result.entries:
                item_ref = _handle(
                    "XI_", {"result_ref": ref, "location": entry.location}
                )
                access._scientific_items[item_ref] = (result, entry.key)

    access_instances = None
    if bundle["format"] in (
        "sabueso.card_exploration@31",
        "sabueso.card_exploration@33",
        "sabueso.card_exploration@35",
    ):
        # Original access instances share one result cache across focal switches.
        # Admission above verifies each result under its own manifest capture.
        shared_cache = next(iter(accesses.values()))._scientific_cache
        for access in accesses.values():
            shared_cache.update(access._scientific_cache)

        if bundle["format"] in (
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        ):
            if bundle["format"] == "sabueso.card_exploration@35":
                from .card_knowledge_comparison_origins_v1 import (
                    restore as restore_access_origins,
                )
            else:
                from .card_protein_context_origins_v1 import (
                    restore as restore_access_origins,
                )
        else:
            from .card_sequence_change_origins_v1 import (
                restore as restore_access_origins,
            )

        access_instances = restore_access_origins(bundle, accesses, session)

    shared_item_refs = (
        {}
        if representation is not None
        and bundle["format"] == "sabueso.card_exploration@35"
        else None
    )

    def node(key, visiting=None):
        if key in nodes:
            return nodes[key]
        visiting = set() if visiting is None else visiting
        _require(
            key in bundle["views"] and key not in visiting,
            "Saved navigation is missing or cyclic.",
        )
        visiting.add(key)
        record = bundle["views"][key]
        flags = deepcopy(record["flags"])
        accepted_flags = set(_FLAGS)
        if (
            bundle["format"]
            in (
                "sabueso.card_exploration@8",
                "sabueso.card_exploration@9",
                "sabueso.card_exploration@10",
                "sabueso.card_exploration@11",
                "sabueso.card_exploration@12",
                "sabueso.card_exploration@15",
                "sabueso.card_exploration@17",
                "sabueso.card_exploration@19",
                "sabueso.card_exploration@21",
                "sabueso.card_exploration@23",
                "sabueso.card_exploration@25",
                "sabueso.card_exploration@27",
                "sabueso.card_exploration@29",
                "sabueso.card_exploration@31",
                "sabueso.card_exploration@33",
                "sabueso.card_exploration@35",
            )
            and "_component_navigation" in flags
        ):
            accepted_flags.add("_component_navigation")
            _require(
                isinstance(flags["_component_navigation"], dict),
                "Original component request requires a retained mapping.",
            )
        _require(
            set(flags) == accepted_flags,
            "Missing or unknown saved presentation member.",
        )
        _require(
            all(
                type(flags[name]) is bool
                for name in (
                    "_route_catalog",
                    "_question_catalog",
                    "_link_panel",
                    "_context_only",
                )
            ),
            "Saved presentation flags require booleans.",
        )
        _require(
            isinstance(flags["title"], str)
            and flags["presentation"] in ("summary", "table", "detail")
            and (flags["_focus"] is None or isinstance(flags["_focus"], str)),
            "Unsupported saved presentation shape.",
        )
        focal = record["focal"]
        _require(focal in captures, "Saved focal capture is missing.")
        if focal not in accesses:
            accesses[focal] = _access(
                captures,
                bundle["inputs"],
                deepcopy(bundle["objects"]),
                deepcopy(bundle["locations"]),
                focal,
            )
        explorer_access = accesses[focal]
        selection_access = explorer_access
        if access_instances is not None:
            binding = bundle[
                "knowledge_comparison_access_origins"
                if bundle["format"] == "sabueso.card_exploration@35"
                else "protein_context_access_origins"
                if bundle["format"]
                in ("sabueso.card_exploration@33", "sabueso.card_exploration@35")
                else "sequence_change_access_origins"
            ]["views"][key]
            explorer_access = access_instances[binding["explorer"]]
            selection_access = access_instances[binding["selection"]]
        explorer = _explorer(explorer_access, session)
        explorer._origin = (
            node(record["explorer_origin"], visiting)
            if record["explorer_origin"] is not None
            else None
        )
        spec = record["selection"]
        scientific_ref = spec.get("scientific_result_ref")
        _require(
            scientific_ref is None
            or (
                scientific_ref in scientific_results
                and bundle["scientific_results"][scientific_ref]["focal"] == focal
            ),
            "Foreign scientific result capture.",
        )
        _require(
            flags["_focus"] is None or scientific_ref is not None,
            "Literal views cannot have a scientific detail focus.",
        )
        operation = flags["_display_request"]
        if isinstance(operation, dict) and "equals_encoding" in operation:
            bioactivity_quantity = (
                bundle["format"]
                in (
                    "sabueso.card_exploration@17",
                    "sabueso.card_exploration@19",
                    "sabueso.card_exploration@21",
                    "sabueso.card_exploration@23",
                    "sabueso.card_exploration@25",
                    "sabueso.card_exploration@27",
                    "sabueso.card_exploration@29",
                    "sabueso.card_exploration@31",
                    "sabueso.card_exploration@33",
                    "sabueso.card_exploration@35",
                )
                and flags["_record_panel"] == "bioactivities"
                and operation.get("column") == "measurement"
            )
            _require(
                scientific_ref is not None
                and operation["operation"] == "filter"
                and (operation["column"] == "resolution" or bioactivity_quantity)
                and operation.pop("equals_encoding") == "quantity_record",
                "Unknown saved display quantity encoding.",
            )
            from pyunitwizard import QuantityRecord

            if bioactivity_quantity:
                from .card_bioactivity_selection_v1 import QUANTITY_FIELD

                _require(
                    operation.pop("equals_field", None) == QUANTITY_FIELD,
                    "Foreign bioactivity equality quantity field.",
                )
                field, unit = QUANTITY_FIELD, operation.pop("equals_unit", None)
                _require(
                    isinstance(unit, str) and bool(unit),
                    "Missing original bioactivity equality unit.",
                )
            else:
                field, unit = "relationships.has_structure.resolution", "angstrom"
            operation["equals"] = QuantityRecord.from_dict(
                operation["equals"]
            ).to_quantity(field=field, unit=unit)
        selection = AccessSelection(
            selection_access,
            spec["result_ref"],
            spec["selection_ref"],
            tuple(_Entry(**entry) for entry in spec["entries"]),
            spec["context_location"],
            spec["target"],
            spec["operation"],
            spec["slice"],
            _fields=tuple(spec["fields"]),
            _outcome_override=spec["outcome_override"],
            _scientific=scientific_results.get(scientific_ref),
        )
        selection_access._selections.setdefault(selection.selection_ref, selection)
        entries = {
            _handle(
                "XI_", {"result_ref": selection.result_ref, "location": entry.location}
            ): entry
            for entry in selection._entries
        }
        original_membership = None
        if bundle["format"] in (
            "sabueso.card_exploration@27",
            "sabueso.card_exploration@29",
            "sabueso.card_exploration@31",
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        ):
            from .card_exploration_disease_association import original_occurrences

            original_membership = original_occurrences(selection, record)
            if (
                bundle["format"]
                in (
                    "sabueso.card_exploration@29",
                    "sabueso.card_exploration@31",
                    "sabueso.card_exploration@33",
                    "sabueso.card_exploration@35",
                )
                and original_membership is None
            ):
                from .card_exploration_variant import (
                    original_occurrences as variant_occurrences,
                )

                original_membership = variant_occurrences(selection, record)
        if (
            original_membership is None
            and bundle["format"] == "sabueso.card_exploration@35"
        ):
            from .card_exploration_knowledge_comparison import original_occurrences

            original_membership = original_occurrences(selection, record)
        if original_membership is None:
            _require(
                len(entries) == len(selection._entries)
                and len(record["selected"]) == len(set(record["selected"])),
                "Duplicate saved item membership.",
            )
        _require(
            all(ref in entries for ref in record["selected"]),
            "Foreign saved item membership.",
        )
        origin = (
            node(record["origin"], visiting) if record["origin"] is not None else None
        )
        view = CardView(
            explorer,
            selection,
            original_membership
            if original_membership is not None
            else tuple(entries[ref] for ref in record["selected"]),
            _origin=origin,
            _native_override=None
            if scientific_ref is not None
            and scientific_results[scientific_ref].wire["context"]["adapter"]
            not in (
                "ligand_site_exploration@1",
                "quaternary_exploration@1",
                "assembly_generation_exploration@1",
                "assembly_generation_exploration@2",
                "chemical_classification_exploration@1",
                "bioactivity_exploration@1",
                "literature_exploration@1",
                "molecule_activity_context_exploration@1",
                "clinical_exploration@1",
                "disease_association_exploration@1",
                "variant_tissue_context_exploration@1",
                "sequence_change_exploration@1",
                "protein_context_exploration@1",
                "protein_knowledge_comparison_exploration@1",
            )
            else record["native_payload"]
            if owned and record.get("native_encoding", "json") == "json"
            else _decode(
                record["native_payload"], record.get("native_encoding", "json")
            ),
            _saved_state={
                **(record["state"] if owned else deepcopy(record["state"])),
                "_native_encoding": record.get("native_encoding", "json"),
                **(
                    {"_molecule_node_ref": key}
                    if bundle["format"] in MOLECULE_FORMATS
                    else {}
                ),
            },
            **flags,
        )
        _bind_coverage(view, record["native_payload"])
        if selection._scientific is not None:
            registry_entries = (
                selection._scientific.entries
                if selection._scientific.wire["context"]["adapter"]
                in (
                    "ligand_site_exploration@1",
                    "quaternary_exploration@1",
                    "assembly_generation_exploration@1",
                    "assembly_generation_exploration@2",
                    "chemical_classification_exploration@1",
                    "bioactivity_exploration@1",
                    "literature_exploration@1",
                    "molecule_activity_context_exploration@1",
                    "clinical_exploration@1",
                    "disease_association_exploration@1",
                    "variant_tissue_context_exploration@1",
                    "sequence_change_exploration@1",
                    "protein_context_exploration@1",
                    "protein_knowledge_comparison_exploration@1",
                )
                else selection._entries
            )
            for entry in registry_entries:
                explorer.access._scientific_items[CardItem(view, entry).item_ref] = (
                    selection._scientific,
                    entry.key,
                )
        if shared_item_refs is not None and original_membership is None:
            # Each selected ref was resolved in the freshly hashed entry map.
            # The independent display and typed entry checks still follow.
            view_ref = view._view_ref(record["selected"])
            shared_item_refs[key] = tuple(entries)
        else:
            view_ref = view.view_ref
        _require(view_ref == record["view_ref"], "Saved presentation identity differs.")
        nodes[key] = view
        visiting.remove(key)
        return view

    for key in bundle["views"]:
        node(key)
    for kind in ("explanations", "links"):
        for key, ref in bundle["navigation"][kind].items():
            _require(
                ref in nodes, "Required saved support/navigation member is missing."
            )
            session[kind][key] = nodes[ref]
    retained_views = dict(session["views"])
    if bundle["format"] in (
        "sabueso.card_exploration@7",
        "sabueso.card_exploration@8",
        "sabueso.card_exploration@9",
        "sabueso.card_exploration@10",
        "sabueso.card_exploration@11",
        "sabueso.card_exploration@12",
        "sabueso.card_exploration@15",
        "sabueso.card_exploration@17",
        "sabueso.card_exploration@19",
        "sabueso.card_exploration@21",
        "sabueso.card_exploration@23",
        "sabueso.card_exploration@25",
        "sabueso.card_exploration@27",
        "sabueso.card_exploration@29",
        "sabueso.card_exploration@31",
        "sabueso.card_exploration@33",
        "sabueso.card_exploration@35",
    ):
        from .card_explanation_request_binding_v2 import (
            verify as verify_explanation_request,
        )
    else:
        from .card_explanation_request_binding_v1 import (
            verify as verify_explanation_request,
        )

    for view in nodes.values():
        if bundle["format"] in (
            "sabueso.card_exploration@31",
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        ):
            if bundle["format"] in (
                "sabueso.card_exploration@33",
                "sabueso.card_exploration@35",
            ):
                from .card_exploration_protein_context import (
                    is_context as variant_context,
                )
            else:
                from .card_exploration_sequence_change import (
                    is_context as variant_context,
                )
            if bundle["format"] in (
                "sabueso.card_exploration@33",
                "sabueso.card_exploration@35",
            ):
                from .card_exploration_protein_context import is_links as variant_links
            else:
                from .card_exploration_sequence_change import is_links as variant_links
            if bundle["format"] in (
                "sabueso.card_exploration@33",
                "sabueso.card_exploration@35",
            ):
                from .card_exploration_protein_context import is_view as variant_view
            else:
                from .card_exploration_sequence_change import is_view as variant_view

            if variant_view(view) or variant_context(view) or variant_links(view):
                continue
        elif bundle["format"] == "sabueso.card_exploration@29":
            from .card_exploration_variant import is_context as variant_context
            from .card_exploration_variant import is_links as variant_links
            from .card_exploration_variant import is_view as variant_view

            if variant_view(view) or variant_context(view) or variant_links(view):
                continue
        if bundle["format"] in (
            "sabueso.card_exploration@27",
            "sabueso.card_exploration@29",
            "sabueso.card_exploration@31",
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        ):
            from .card_exploration_disease_association import (
                is_context,
                is_links,
                is_view,
            )

            if is_view(view) or is_context(view) or is_links(view):
                continue
        if bundle["format"] in (
            "sabueso.card_exploration@25",
            "sabueso.card_exploration@27",
            "sabueso.card_exploration@29",
            "sabueso.card_exploration@31",
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        ):
            from .card_exploration_clinical import is_context as clinical_context
            from .card_exploration_clinical import is_links as clinical_links
            from .card_exploration_clinical import is_view as clinical_view

            if clinical_view(view) or clinical_context(view) or clinical_links(view):
                continue
        if bundle["format"] in MOLECULE_FORMATS:
            from .card_exploration_molecule_activity import (
                is_context,
                is_explanation,
                is_view,
            )

            if is_view(view) or is_context(view) or is_explanation(view):
                continue
        if bundle["format"] in (
            "sabueso.card_exploration@19",
            "sabueso.card_exploration@21",
            "sabueso.card_exploration@23",
            "sabueso.card_exploration@25",
            "sabueso.card_exploration@27",
            "sabueso.card_exploration@29",
            "sabueso.card_exploration@31",
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        ):
            from .card_exploration_literature import is_context, is_explanation, is_view

            if is_view(view) or is_explanation(view) or is_context(view):
                continue  # The original @19 predicates own these exact requests.
        if bundle["format"] in (
            "sabueso.card_exploration@17",
            "sabueso.card_exploration@19",
            "sabueso.card_exploration@21",
            "sabueso.card_exploration@23",
            "sabueso.card_exploration@25",
            "sabueso.card_exploration@27",
            "sabueso.card_exploration@29",
            "sabueso.card_exploration@31",
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        ):
            from .card_exploration_bioactivity import (
                is_context as bioactivity_context,
            )
            from .card_exploration_bioactivity import (
                is_explanation as bioactivity_explanation,
            )
            from .card_exploration_bioactivity import (
                is_view as bioactivity_view,
            )

            if (
                bioactivity_view(view)
                or bioactivity_explanation(view)
                or bioactivity_context(view)
            ):
                continue  # The original @17 predicates own these exact requests.
        if bundle["format"] in (
            "sabueso.card_exploration@15",
            "sabueso.card_exploration@17",
            "sabueso.card_exploration@19",
            "sabueso.card_exploration@21",
            "sabueso.card_exploration@23",
            "sabueso.card_exploration@25",
            "sabueso.card_exploration@27",
            "sabueso.card_exploration@29",
            "sabueso.card_exploration@31",
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        ):
            _, target = view._explorer.access._resolve(
                view._selection._target["location"]
            )
            if (
                target["kind"] == "result"
                and target["result_ref"] in view._explorer.access._metadata_refs
            ):
                # @15 owns literal metadata admission; its field names do not
                # opt into the earlier scientific explanation predicates.
                continue
        verify_explanation_request(view)
    if shared_item_refs is not None:
        verify_views(bundle, nodes, shared_literals=True, _item_refs=shared_item_refs)
    else:
        verify_views(bundle, nodes)
    if bundle["format"] in MOLECULE_FORMATS:
        from .card_molecule_activity_operations_v1 import verify

        verify(bundle, nodes)
        session["original_nodes"] = nodes
    session["views"] = retained_views
    session["validation"] = {
        "verifier": VERIFIER,
        "integrity": "verified",
        "independent_expected_digest": expected_digest is not None,
        "bindings": "captured snapshots, literal values/units/support, request and display membership",
        "recorded_navigation_decisions": "original retained_context_links@1/@2/@3/@4, ligand_instance_context_links@1 and structure_declaration_context_links@1 verified against captured source basis",
        "scientific_classifications": "not_supported_by_this_saved_slice",
        "presentation_wording": "recorded",
        "source_authenticity_and_truth": "not_established_by_hashes",
        "scientific_explanation_requests": "scientific_explanation_request_binding@2"
        if bundle["format"]
        in (
            "sabueso.card_exploration@7",
            "sabueso.card_exploration@8",
            "sabueso.card_exploration@9",
            "sabueso.card_exploration@10",
            "sabueso.card_exploration@11",
            "sabueso.card_exploration@12",
            "sabueso.card_exploration@15",
            "sabueso.card_exploration@17",
            "sabueso.card_exploration@19",
            "sabueso.card_exploration@21",
            "sabueso.card_exploration@23",
            "sabueso.card_exploration@25",
            "sabueso.card_exploration@27",
            "sabueso.card_exploration@29",
            "sabueso.card_exploration@31",
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        )
        else "scientific_explanation_request_binding@1",
    }
    if "scientific_results" in bundle:
        from .card_exploration_science import _verification_report

        if bundle["format"] in (
            "sabueso.card_exploration@31",
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        ):
            if bundle["format"] in (
                "sabueso.card_exploration@33",
                "sabueso.card_exploration@35",
            ):
                if bundle["format"] == "sabueso.card_exploration@35":
                    from .card_exploration_knowledge_comparison import (
                        verification_report as _verification_report,
                    )
                else:
                    from .card_exploration_protein_context import (
                        verification_report as _verification_report,
                    )
            else:
                from .card_exploration_sequence_change import (
                    verification_report as _verification_report,
                )
        elif bundle["format"] == "sabueso.card_exploration@29":
            from .card_exploration_variant import (
                verification_report as _verification_report,
            )
        elif bundle["format"] == "sabueso.card_exploration@27":
            from .card_exploration_disease_association import (
                verification_report as _verification_report,
            )
        elif bundle["format"] == "sabueso.card_exploration@25":
            from .card_exploration_clinical import (
                verification_report as _verification_report,
            )
        elif bundle["format"] == "sabueso.card_exploration@23":
            from .card_exploration_molecule_activity_v2 import (
                verification_report as _verification_report,
            )
        elif bundle["format"] == "sabueso.card_exploration@21":
            from .card_exploration_molecule_activity import (
                verification_report as _verification_report,
            )
        elif bundle["format"] == "sabueso.card_exploration@19":
            from .card_exploration_literature import (
                verification_report as _verification_report,
            )
        elif bundle["format"] == "sabueso.card_exploration@17":
            from .card_exploration_bioactivity import (
                verification_report as _verification_report,
            )
        elif bundle["format"] == "sabueso.card_exploration@15":
            from .card_exploration_chemical import (
                verification_report as _verification_report,
            )
        elif bundle["format"] in (
            "sabueso.card_exploration@7",
            "sabueso.card_exploration@8",
            "sabueso.card_exploration@9",
            "sabueso.card_exploration@10",
            "sabueso.card_exploration@11",
            "sabueso.card_exploration@12",
            "sabueso.card_exploration@15",
            "sabueso.card_exploration@17",
            "sabueso.card_exploration@19",
            "sabueso.card_exploration@21",
            "sabueso.card_exploration@23",
            "sabueso.card_exploration@25",
            "sabueso.card_exploration@27",
            "sabueso.card_exploration@29",
            "sabueso.card_exploration@31",
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        ):
            from .card_exploration_assembly_v2 import (
                verification_report as _verification_report,
            )
        elif bundle["format"] in (
            "sabueso.card_exploration@5",
            "sabueso.card_exploration@6",
        ):
            from .card_exploration_assembly import (
                verification_report as _verification_report,
            )

        session["validation"].update(_verification_report(bundle))
    if bundle["format"] in (
        "sabueso.card_exploration@7",
        "sabueso.card_exploration@8",
        "sabueso.card_exploration@9",
        "sabueso.card_exploration@10",
        "sabueso.card_exploration@11",
        "sabueso.card_exploration@12",
        "sabueso.card_exploration@15",
    ):
        session["validation"].update(
            recorded_navigation_decisions="Original assembly_generation_links@2 and earlier original assembly/structure link policies independently verified.",
        )
    if bundle["format"] == "sabueso.card_exploration@8":
        from .card_assembly_component_context_v1 import VERIFIER as COMPONENT_VERIFIER

        session["validation"].update(
            verifier=COMPONENT_VERIFIER,
            recorded_navigation_decisions="Original structure question @3/request @2 and declared component list/detail @1 verified against exact original declarations, positions and sources; earlier policies preserved.",
        )
    if bundle["format"] == "sabueso.card_exploration@12":
        from .card_modelcif_regions_v1 import VERIFIER as NATIVE_VERIFIER

        session["validation"].update(
            verifier=NATIVE_VERIFIER,
            recorded_navigation_decisions="Original native reference context @1, exact sequence interval request @1 and navigation @8 independently verified; earlier navigation bindings preserved. No atomic mapping or source truth is established.",
        )
    if bundle["format"] == "sabueso.card_exploration@11":
        from .card_context_support_v1 import VERIFIER as SUPPORT_VERIFIER

        session["validation"].update(
            verifier=SUPPORT_VERIFIER,
            recorded_navigation_decisions="Complete original shared support, exact source membership/destinations and earlier original navigation bindings independently verified.",
        )
    if bundle["format"] == "sabueso.card_exploration@10":
        from .card_model_fragment_regions_v2 import VERIFIER as RANGE_VERIFIER

        session["validation"].update(
            verifier=RANGE_VERIFIER,
            recorded_navigation_decisions="Original range-alias context @2, whole/fragment requests @2 and navigation @6 independently verified; earlier bindings preserved.",
        )
    if bundle["format"] == "sabueso.card_exploration@9":
        from .card_model_fragment_regions_v1 import VERIFIER as FRAGMENT_VERIFIER

        session["validation"].update(
            verifier=FRAGMENT_VERIFIER,
            recorded_navigation_decisions="Original exact source fragment sequence/reference request @1 and navigation @5 independently verified; whole-model and earlier bindings preserved.",
        )
    if bundle["format"] == "sabueso.card_exploration@6":
        from .card_structure_context_v2 import VERIFIER as STRUCTURE_VERIFIER

        session["validation"].update(
            verifier=STRUCTURE_VERIFIER,
            recorded_navigation_decisions="Original structure_declaration_context_links@2 and structure_assembly_request@1 verified against exact declaration, request and destination; earlier original link policies preserved.",
        )
    from .card_exploration_sites import FORMAT as SITE_FORMAT
    from .card_exploration_sites import VERIFIER as SITE_VERIFIER

    if bundle["format"] == SITE_FORMAT:
        session["validation"].update(
            verifier=SITE_VERIFIER,
            scientific_classifications=session["validation"][
                "scientific_classifications"
            ],
        )
    if bundle["format"] == "sabueso.card_exploration@4":
        from .card_exploration_quaternary import VERIFIER as QUAT_VERIFIER

        session["validation"]["verifier"] = QUAT_VERIFIER
    root = nodes[bundle["root_navigation_ref"]]
    _require(
        root.view_ref == bundle["root_view_ref"], "Saved root view binding differs."
    )
    if _investigation_readings:
        from .card_ligand_investigation_reading_v1 import verify_navigation

        session["ligand_investigation_readings"] = verify_navigation(
            _investigation_readings, nodes
        )
    if _navigation_nodes is not None:
        _navigation_nodes.update(nodes)
    if representation is not None:
        session["validation"].update(representation)
    if bundle["format"] == "sabueso.card_exploration@15":
        session["validation"]["recorded_navigation_decisions"] = (
            "Original chemical classes/roles, source/field/identity routes and retained earlier navigation independently verified; source authenticity remains unknown."
        )
    from .card_bioactivity_dispatch import remember_root_scope

    remember_root_scope(root)
    return root


def saved_item_operation(item, kind):
    if item._view._explorer._session.get("format") == "sabueso.card_exploration@35":
        from .card_exploration_knowledge_comparison import (
            is_context,
            is_view,
            item_operation,
            open_retained_child,
        )

        if is_view(item._view) or is_context(item._view):
            return (
                item_operation(item, kind)
                if is_view(item._view) or item._view._link_panel
                else open_retained_child(item)
                if kind == "open"
                else None
            )
    if item._view._explorer._session.get("format") in (
        "sabueso.card_exploration@33",
        "sabueso.card_exploration@35",
    ):
        from .card_exploration_protein_context import (
            is_context,
            is_view,
            item_operation,
            open_retained_child,
        )

        if is_view(item._view) or is_context(item._view):
            return (
                item_operation(item, kind)
                if is_view(item._view) or item._view._link_panel
                else open_retained_child(item)
                if kind == "open"
                else None
            )
    if item._view._explorer._session.get("format") in (
        "sabueso.card_exploration@31",
        "sabueso.card_exploration@33",
        "sabueso.card_exploration@35",
    ):
        from .card_exploration_sequence_change import is_view as change_view
        from .card_exploration_sequence_change import item_operation as change_operation

        if change_view(item._view):
            return change_operation(item, kind)
    from .card_exploration_variant import is_context as variant_context
    from .card_exploration_variant import is_links as variant_links
    from .card_exploration_variant import is_view as variant_view

    if variant_view(item._view) or (
        (variant_context(item._view) or variant_links(item._view))
        and item._view._link_panel
    ):
        from .card_exploration_variant import item_operation as variant_operation

        return variant_operation(item, kind)
    from .card_exploration_disease_association import is_context, is_links, is_view

    if is_view(item._view) or (
        (is_context(item._view) or is_links(item._view)) and item._view._link_panel
    ):
        from .card_exploration_disease_association import item_operation

        return item_operation(item, kind)
    from .card_exploration_clinical import is_context as clinical_context
    from .card_exploration_clinical import is_links as clinical_links
    from .card_exploration_clinical import is_view as clinical_view
    from .card_exploration_clinical import item_operation

    if clinical_view(item._view) or (
        (clinical_context(item._view) or clinical_links(item._view))
        and item._view._link_panel
    ):
        return item_operation(item, kind)
    if (
        item._view._explorer._session.get("format") in MOLECULE_FORMATS
        and item._view._record_panel == "activity_context"
    ):
        from .card_molecule_activity_operations_v1 import saved_item

        return saved_item(item, kind)
    explorer = item._view._explorer
    view = explorer._session[kind].get(operation_key(item))
    if view is None:
        return not_saved(explorer, f"This item's {kind} were not retained.", item._view)
    return replace(
        view,
        _explorer=explorer,
        _origin=item.open()
        if kind == "links"
        and item._view._record_panel
        not in (
            "chemical_classification",
            "ligand_site_comparisons",
            "quaternary_interpretation",
            "assembly_generation",
            "bioactivities",
            "literature",
        )
        else item._view,
        _display_request=None,
        _request=item._view.request
        if item._view._record_panel in ("bioactivities", "literature")
        else view._request,
    )


def not_saved(explorer, reason, origin=None):
    view = explorer._metadata(
        {"outcome": "not_saved", "reason": reason},
        "Not saved in this exploration",
        origin,
    )
    return replace(
        view,
        _selected=(),
        _selection=replace(view._selection, _entries=()),
        _status="not_saved",
        _reason=reason,
    )


def saved_topic(explorer, topic, origin, options):
    if (
        topic == "comparative_context"
        and isinstance(options, dict)
        and options.get("mode") == "knowledge"
        and explorer._session.get("format") == "sabueso.card_exploration@35"
    ):
        from .card_exploration_knowledge_comparison import saved_topic as original_topic

        return original_topic(explorer, topic, origin, options)
    if (
        topic in ("comparative_context", "associations")
        and explorer.profile == "protein"
        and explorer._session.get("format")
        in ("sabueso.card_exploration@33", "sabueso.card_exploration@35")
    ):
        if explorer._session.get("format") == "sabueso.card_exploration@35":
            from .card_exploration_knowledge_comparison import (
                saved_older_topic as original_topic,
            )
        else:
            from .card_exploration_protein_context import saved_topic as original_topic

        return original_topic(explorer, topic, origin, options)
    from .card_exploration_quaternary import unrestricted as quaternary_unrestricted
    from .card_exploration_sites import unrestricted
    from .card_structure_selection_v1 import original

    if not isinstance(topic, str) or (
        options is not None and not isinstance(options, dict)
    ):
        raise ArgumentError("Use a declared topic key and options mapping or None.")
    if topic == "sequence_changes":
        if explorer._session.get("format") in (
            "sabueso.card_exploration@31",
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        ):
            from .card_exploration_sequence_change import saved_topic as change_topic

            return change_topic(explorer, origin, options)
        return not_saved(
            explorer,
            "This format retains no independent sequence-change topic.",
            origin,
        )
    if topic == "variants":
        if explorer._session.get("format") in (
            "sabueso.card_exploration@29",
            "sabueso.card_exploration@31",
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        ):
            from .card_exploration_variant import saved_topic as variant_topic

            return variant_topic(explorer, origin, options)
        return not_saved(
            explorer, "This format retains no independent variant topic.", origin
        )
    if topic == "associations" and explorer._session.get("format") in (
        "sabueso.card_exploration@27",
        "sabueso.card_exploration@29",
        "sabueso.card_exploration@31",
        "sabueso.card_exploration@33",
        "sabueso.card_exploration@35",
    ):
        from .card_exploration_disease_association import saved_topic as disease_topic

        return disease_topic(explorer, origin, options)
    if topic == "associations":
        from .card_disease_association_access import options_for_associations

        options_for_associations(options)
        return not_saved(
            explorer,
            "Independent original disease association saved reading is not implemented.",
            origin,
        )
    if topic == "clinical":
        from .card_exploration_clinical import saved_topic as clinical_topic

        return clinical_topic(explorer, origin, options)
    if topic == "activity_context":
        if explorer._session.get("format") in MOLECULE_FORMATS:
            from .card_exploration_molecule_activity import (
                saved_topic as molecule_saved_topic,
            )

            return molecule_saved_topic(explorer, origin, options)
        return not_saved(
            explorer,
            "This molecule-target interpretation was not retained with an independent original verifier; start a new explicit local interpretation from the captures.",
            origin,
        )
    if topic == "bioactivities":
        from .card_bioactivity_dispatch import binding

        return binding(explorer.access).saved_topic(explorer, origin, options)
    if topic == "literature":
        from .card_exploration_literature import saved_topic as literature_saved_topic

        return literature_saved_topic(explorer, origin, options)
    if topic in ("content", "sources", "quality") or (
        topic == "coverage" and not explorer._nature_topics
    ):
        return explorer._live_topic(topic, origin, options)
    if topic not in (
        *explorer._topics,
        "structures",
        "function",
        "chemistry",
        "properties",
        "definition",
        "classification",
        "identity",
    ):
        raise ArgumentError("Unknown saved topic.")
    if topic == "structures":
        from .card_exploration_science import _options

        options = _options(options)
    elif options not in (None, {}):
        raise ArgumentError("This topic has no scientific options.")
    if topic == "classification" and explorer.profile == "small_molecule":
        from .card_exploration_chemical import saved_topic as chemical_saved_topic

        return chemical_saved_topic(explorer, origin)
    for view in list(explorer._session["views"].values()):
        if (
            view._saved_state is not None
            and view._explorer.access._focal_key == explorer.access._focal_key
            and (
                view._field_panel == topic
                or (
                    topic
                    in (
                        "classification",
                        "coverage",
                        "ligand_site_comparisons",
                        "quaternary_interpretation",
                    )
                    and view._record_panel == topic
                    and (
                        topic
                        not in ("ligand_site_comparisons", "quaternary_interpretation")
                        or (
                            unrestricted(view._selection)
                            if topic == "ligand_site_comparisons"
                            else quaternary_unrestricted(view._selection)
                        )
                    )
                )
                or (
                    topic == "structures"
                    and original(view._selection)
                    and view._selection._scientific.wire["context"]["adapter"]
                    == "structure_exploration@1"
                    and view._selection._scientific.options == options
                    and view._focus is None
                )
            )
            and view._selected == view._selection._entries
            and view._display_request is None
            and view.request is None
        ):
            return replace(
                view,
                _explorer=explorer,
                _origin=explorer._origin if origin is None else origin,
            )
    return not_saved(
        explorer,
        f"Topic {topic!r} was not retained with a supported historical verifier.",
        origin,
    )


def saved_answer(explorer, question, options, origin):
    if (
        question == "knowledge_differences"
        and explorer._session.get("format") == "sabueso.card_exploration@35"
    ):
        from .card_exploration_knowledge_comparison import saved_topic as original_topic

        return original_topic(
            explorer,
            "comparative_context",
            origin,
            {**options, "mode": "knowledge"},
            question=question,
        )
    if question in (
        "related_proteins",
        "protein_associations",
        "sequence_differences",
    ) and explorer._session.get("format") in (
        "sabueso.card_exploration@33",
        "sabueso.card_exploration@35",
    ):
        if explorer._session.get("format") == "sabueso.card_exploration@35":
            from .card_exploration_knowledge_comparison import (
                saved_older_topic as original_topic,
            )
        else:
            from .card_exploration_protein_context import saved_topic as original_topic

        topic = (
            "associations"
            if question == "protein_associations"
            else "comparative_context"
        )
        if question == "sequence_differences":
            options = {**options, "mode": "sequence"}
        return original_topic(explorer, topic, origin, options, question=question)
    if question == "sequence_changes" and explorer._session.get("format") in (
        "sabueso.card_exploration@31",
        "sabueso.card_exploration@33",
        "sabueso.card_exploration@35",
    ):
        from .card_exploration_sequence_change import saved_topic as change_topic

        return change_topic(explorer, origin, options, question=True)
    if question in (
        "variant_tissue_context",
        "isoform_tissue_context",
    ) and explorer._session.get("format") in (
        "sabueso.card_exploration@29",
        "sabueso.card_exploration@31",
        "sabueso.card_exploration@33",
        "sabueso.card_exploration@35",
    ):
        from .card_exploration_variant import saved_topic as variant_topic

        mode = "variants" if question == "variant_tissue_context" else "isoforms"
        if "mode" in options and options["mode"] != mode:
            raise ArgumentError(
                "The requested tissue-context question requires its matching mode."
            )
        return variant_topic(explorer, origin, {**options, "mode": mode}, question=True)
    if (
        question == "retained_associations"
        and explorer.profile == "disease"
        and explorer._session.get("format")
        in (
            "sabueso.card_exploration@27",
            "sabueso.card_exploration@29",
            "sabueso.card_exploration@31",
            "sabueso.card_exploration@33",
            "sabueso.card_exploration@35",
        )
    ):
        from .card_exploration_disease_association import saved_topic as disease_topic

        return disease_topic(explorer, origin, options, question=True)
    if question == "retained_associations" and explorer.profile == "disease":
        return saved_topic(explorer, "associations", origin, options)
    if question == "clinical_context" and explorer.profile == "small_molecule":
        from .card_exploration_clinical import saved_topic as clinical_topic

        return clinical_topic(explorer, origin, options, question=True)
    if question == "measured_targets" and explorer.profile == "small_molecule":
        if explorer._session.get("format") in MOLECULE_FORMATS:
            from .card_exploration_molecule_activity import (
                saved_answer as molecule_saved_answer,
            )

            return molecule_saved_answer(explorer, options, origin)
        if not isinstance(options, dict):
            raise ArgumentError("Question options require a mapping.")
        return not_saved(
            explorer,
            "This new molecule-target question was not retained in the original exploration.",
            origin,
        )
    if question == "publications":
        from .card_exploration_literature import saved_answer as literature_saved_answer

        return literature_saved_answer(explorer, options, origin)
    if question == "measured_molecules" and explorer.profile == "protein":
        from .card_bioactivity_dispatch import history, retained_options

        reader = history(explorer.access)
        options = retained_options(explorer.access, options, adapter=reader.ADAPTER)
        options = reader.options_for_bioactivities(options)
        request = {
            "question": question,
            "topic": "bioactivities",
            "options": options,
        }
        for view in explorer._session["views"].values():
            if (
                view._saved_state is not None
                and view._record_panel == "bioactivities"
                and view._selection._scientific is not None
                and view._selection._scientific.options == options
                and view._explorer.access._focal_key == explorer.access._focal_key
                and view.request == request
                and view._display_request is None
                and view._selected == view._selection._entries
                and view.presentation != "detail"
            ):
                return replace(
                    view,
                    _explorer=explorer,
                    _origin=explorer._origin if origin is None else origin,
                )
        return not_saved(
            explorer,
            "This bioactivity question and its effective options were not retained.",
            origin,
        )
    if (
        not isinstance(question, str)
        or (
            question not in ("ligand_site_comparisons", "quaternary_interpretation")
            and question not in explorer._questions
        )
        or not isinstance(options, dict)
    ):
        raise ArgumentError("Use a registered question and an options mapping.")
    if question == "region_coverage":
        from .card_exploration_science import _options

        sequence_ref = options.get("sequence_ref")
        if sequence_ref is not None and (
            not isinstance(sequence_ref, str) or not sequence_ref.strip()
        ):
            raise ArgumentError("sequence_ref requires an explicit nonempty string.")
        if set(options) - {"sequence_ref", "region", "include_fragments"}:
            raise ArgumentError("Unknown region question option.")
        options = {
            "sequence_ref": options.get("sequence_ref"),
            **_options(
                {key: value for key, value in options.items() if key != "sequence_ref"}
            ),
        }
    for view in list(explorer._session["views"].values()):
        if (
            view._saved_state is not None
            and view._explorer.access._focal_key == explorer.access._focal_key
            and view.request is not None
            and view.request["question"] == question
            and (
                view._field_panel
                == (
                    question
                    if question
                    in ("ligand_site_comparisons", "quaternary_interpretation")
                    else explorer._questions[question]["topic"]
                )
                or (
                    view._selection._scientific is not None
                    and question
                    not in ("ligand_site_comparisons", "quaternary_interpretation")
                    and explorer._questions[question]["topic"] == "structures"
                    and view._focus is None
                )
                or (
                    view._record_panel == "chemical_classification"
                    and question == "classification"
                    and explorer.profile == "small_molecule"
                )
                or (
                    view._record_panel
                    in (
                        "classification",
                        "ligand_site_comparisons",
                        "quaternary_interpretation",
                        "bioactivities",
                    )
                    and view._record_panel
                    == (
                        question
                        if question
                        in ("ligand_site_comparisons", "quaternary_interpretation")
                        else explorer._questions[question]["topic"]
                    )
                )
                or (
                    question == "region_coverage"
                    and isinstance(view.native_payload, dict)
                    and view.native_payload.get("question") == question
                )
            )
            and view._display_request is None
            and view.request["options"] == options
            and view._selected == view._selection._entries
        ):
            return replace(
                view,
                _explorer=explorer,
                _origin=explorer._origin if origin is None else origin,
            )
    if question == "region_coverage":
        from sabueso._private.argdigest.argument.region import digest_region

        if set(options) - {"sequence_ref", "region", "include_fragments"}:
            raise ArgumentError("Unknown region question option.")
        if (
            "include_fragments" in options
            and type(options["include_fragments"]) is not bool
        ):
            raise ArgumentError("include_fragments must be True or False.")
        digest_region(options.get("region"))
    elif options and question != "measured_molecules":
        raise ArgumentError("This question has no scientific options.")
    return not_saved(
        explorer,
        f"Question {question!r} and these effective inputs were not retained.",
        origin,
    )


def start_new(explorer):
    # Share only immutable captures; all materialized interpretations and session
    # ownership are fresh. No caller Card serialization, current store or source.
    access = _access(
        explorer.access._captures,
        explorer.access._inputs,
        {},
        {},
        explorer.access._focal_key,
    )
    access._mode = "live"
    return _explorer(access, {"views": {}, "explanations": {}, "links": {}})


def save_selection(selection, path, overwrite, **transport_options):
    # Validate even with ArgDigest skipped, before any session preparation.
    transport.compression_option(transport_options.get("compression", "none"))
    for name in ("max_encoded_bytes", "max_decoded_bytes"):
        transport.byte_budget(name, transport_options.get(name, transport.BYTE_LIMIT))
    transport.byte_budget(
        "max_logical_bytes", transport_options.get("max_logical_bytes", 268435456)
    )
    _require(
        can_save_selection(selection),
        "Scientific selection persistence requires an unsupported historical verifier.",
    )
    session = selection._access._exploration_session
    if session is None:
        session = {"views": {}, "explanations": {}, "links": {}}
    if (
        selection._access.mode == "saved"
        and session.get("format") in MOLECULE_FORMATS
        and selection._scientific is not None
        and selection._scientific.wire["context"]["adapter"]
        == "molecule_activity_context_exploration@1"
    ):
        from .card_molecule_activity_operations_v1 import saved_machine_view

        original = saved_machine_view(selection)
        _require(
            original is not None, "The exact molecule machine request was not retained."
        )
        return save_exploration(
            original, path, overwrite=overwrite, **transport_options
        )
    for original in session["views"].values():
        if (
            original._selection is selection
            and original._machine_ref == selection.selection_ref
            and original._origin is None
            and original.presentation == "summary"
            and original._display_request is None
        ):
            return save_exploration(
                original, path, overwrite=overwrite, **transport_options
            )
    return save_exploration(
        _machine_view(selection, session),
        path,
        overwrite=overwrite,
        **transport_options,
    )


def _machine_view(selection, session):
    """Wrap an observed selection with the same flags used by explicit saving."""
    explorer = _explorer(selection._access, session)
    from .card_exploration_sites import TOPIC, is_result

    flags = {}
    from .card_exploration_chemical import is_result as is_chemical_result

    if selection._scientific is not None and selection._scientific.wire.get(
        "context", {}
    ).get("adapter") in (
        "bioactivity_exploration@1",
        "literature_exploration@1",
        "molecule_activity_context_exploration@1",
        "clinical_exploration@1",
        "disease_association_exploration@1",
        "variant_tissue_context_exploration@1",
        "sequence_change_exploration@1",
        "protein_context_exploration@1",
        "protein_knowledge_comparison_exploration@1",
    ):
        flags = {
            "_record_panel": {
                "literature_exploration@1": "literature",
                "bioactivity_exploration@1": "bioactivities",
                "molecule_activity_context_exploration@1": "activity_context",
                "clinical_exploration@1": "clinical",
                "disease_association_exploration@1": "associations",
                "variant_tissue_context_exploration@1": "variants",
                "sequence_change_exploration@1": "sequence_changes",
                "protein_context_exploration@1": "protein_context",
                "protein_knowledge_comparison_exploration@1": "protein_context",
            }[selection._scientific.wire["context"]["adapter"]],
            "_native_override": selection._scientific.wire["native_payload"],
            "_context_override": selection._scientific.wire["context"],
            "_status": selection._scientific.wire["outcome"]["status"],
            "_reason": selection._scientific.wire["outcome"]["reason"],
        }
    elif is_chemical_result(selection._scientific):
        flags = {
            "_record_panel": "chemical_classification",
            "_native_override": selection._scientific.wire["native_payload"],
            "_context_override": selection._scientific.wire["context"],
            "_status": selection._scientific.wire["outcome"]["status"],
            "_reason": selection._scientific.wire["outcome"]["reason"],
        }
    elif selection._scientific is not None and selection._scientific.wire["context"][
        "adapter"
    ] in ("assembly_generation_exploration@1", "assembly_generation_exploration@2"):
        flags = {
            "_record_panel": "assembly_generation",
            "_native_override": selection._scientific.wire["native_payload"],
            "_context_override": selection._scientific.wire["context"],
            "_status": selection._scientific.wire["outcome"]["status"],
            "_reason": selection._scientific.wire["outcome"]["reason"],
        }
    elif (
        selection._scientific is not None
        and selection._scientific.wire["context"]["adapter"]
        == "quaternary_exploration@1"
    ):
        flags = {
            "_record_panel": "quaternary_interpretation",
            "_native_override": selection._scientific.wire["native_payload"],
            "_context_override": selection._scientific.wire["context"],
            "_status": selection._scientific.wire["outcome"]["status"],
            "_reason": selection._scientific.wire["outcome"]["reason"],
        }
    elif is_result(selection._scientific):
        flags = {
            "_record_panel": TOPIC,
            "_native_override": selection._scientific.wire["native_payload"],
            "_context_override": selection._scientific.wire["context"],
            "_status": selection._scientific.wire["outcome"]["status"],
            "_reason": selection._scientific.wire["outcome"]["reason"],
        }
    view = CardView(
        explorer,
        selection,
        selection._entries,
        "Saved machine selection",
        _machine_ref=selection.selection_ref,
        **flags,
    )
    return view


def missing_selection(access, topic, options, projection, selection_query=None):
    location = access._object_location(
        {
            "topic": topic,
            "options": options,
            "fields": list(projection),
            "outcome": "not_saved",
            **(
                {"selection_query": selection_query}
                if selection_query is not None
                else {}
            ),
        }
    )
    selection = access.read(location)
    return replace(
        selection,
        _entries=(),
        _outcome_override={
            "status": "not_saved",
            "reason": "No supported retained scientific selection is available.",
        },
    )
