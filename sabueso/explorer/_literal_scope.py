"""Native Card views detached from a completely admitted local workspace."""

from collections.abc import Mapping
from dataclasses import asdict, fields, replace

from sabueso.core.card_access import AccessSelection, _Entry
from sabueso.core.card_capture import _RECORD_STORES, _Capture
from sabueso.core.card_exploration import CardView
from sabueso.core.card_exploration_storage import (
    _FLAGS,
    _access,
    _explorer,
    operation_key,
)
from sabueso.core.card_ligand_site_history_v1 import restore_result
from sabueso.core.errors import StorageError
from sabueso.core.snapshot import canonical_json

SITE_TOPIC = "ligand_site_comparisons"
SITE_LINKS = "ligand_site_context_links@1"


class _Captures(Mapping):
    def __init__(self, keys, focal, capture):
        self.keys_in_scope, self.focal, self.capture = keys, focal, capture

    def __getitem__(self, key):
        if key != self.focal:
            raise KeyError(key)
        return self.capture

    def __iter__(self):
        return iter(self.keys_in_scope)

    def __len__(self):
        return len(self.keys_in_scope)


def _supported_selection(view):
    return (
        view._component_navigation is None
        and view._workload is None
        and not view._context_only
        and view.explorer._origin is None
        and (view._selection._scientific is None or site_view(view))
    )


def source_view(view, *, entire_store=False):
    if view._context_only or view._selection._scientific is not None:
        return False
    _, location = view.explorer.access._resolve(view._selection._target["location"])
    segments = location["segments"]
    return (
        location["kind"] == "card"
        and location["snapshot_id"] == view.explorer.access._focal.snapshot
        and bool(segments)
        and (not entire_store or len(segments) == 1)
        and segments[0] == {"type": "Key", "value": "source_assertion_store"}
    )


def site_view(view):
    if (
        view._record_panel != SITE_TOPIC
        or view.explorer is None
        or len(view.explorer.access._captures) != 1
    ):
        return False
    result = view._selection._scientific
    if result is not None:
        wire = result.wire
    else:
        wire = view.explorer.access._objects.get(view.result_ref, {})
        if not wire:
            wire, _ = view.explorer.access._resolve(view._selection._target["location"])
    return wire.get("context", {}).get("adapter") == "ligand_site_exploration@1"


def site_links(view):
    value = view.native_payload if view._link_panel else None
    return isinstance(value, dict) and value.get("rule") == SITE_LINKS


def _freeze_view(view, origin, objects, locations, scientific):
    selection = view._selection
    result = selection._scientific
    if result is not None:
        scientific[selection.result_ref] = result.wire
        objects[selection.result_ref] = result.wire
    for lookup in (selection._target["location"], selection._context_location):
        value, address = view.explorer.access._resolve(lookup)
        if address["kind"] == "result":
            objects[address["result_ref"]] = (
                view.explorer.access._objects[address["result_ref"]]
                if address["segments"]
                else value
            )
        if lookup["kind"] == "lookup":
            locations[lookup["location_ref"]] = address
    entry_positions = {
        id(entry): index for index, entry in enumerate(selection._entries)
    }
    return {
        "selection": {
            field.name: getattr(selection, field.name)
            for field in fields(selection)
            if field.name not in {"_access", "_entries", "_scientific"}
        },
        "entries": [asdict(entry) for entry in selection._entries],
        "selected": [entry_positions[id(entry)] for entry in view._selected],
        "origin": origin,
        "flags": {
            name: getattr(view, name)
            for name in (*_FLAGS, "_saved_state", "_native_override")
        },
        "scientific": selection.result_ref if result is not None else None,
    }


def _freeze_operation(view, shared):
    dependencies = {name: {} for name in shared}
    # The native saved operation supplies the exact current origin on use.
    state = _freeze_view(view, None, **dependencies)
    return {
        "view": state,
        **{
            name: {
                ref: value
                for ref, value in records.items()
                if ref not in shared[name] or shared[name][ref] is not value
            }
            for name, records in dependencies.items()
        },
    }


def freeze(views, *, include_sites=False, store_operation=None):
    """Carry the exact original view, rather than regenerating its route catalog."""
    access = views[0].explorer.access if _supported_selection(views[0]) else None
    if access is None or any(
        not _supported_selection(view)
        or view.explorer.access.context != access.context
        or not (
            view._route_catalog
            and view.title == "Card overview"
            or source_view(view)
            or site_view(view)
            or site_links(view)
        )
        for view in views
    ):
        return None
    owner = views[0].explorer
    operations = {name: {} for name in ("links", "explanations")}
    pending = {name: {} for name in operations}
    capabilities = owner.capabilities
    if (
        include_sites
        and SITE_TOPIC in capabilities["scientific_topics"]
        and len(access._captures) == 1
    ):
        site = owner.view(SITE_TOPIC)
        if site_view(site):
            views = [*views, site]
            for item in site.items():
                key = operation_key(item)
                for kind, retained in operations.items():
                    member = owner._session[kind].get(key)
                    if member is not None:
                        if store_operation is None:
                            retained[key] = len(views)
                            views.append(replace(member, _origin=site))
                        else:
                            pending[kind][key] = member
    dependencies = {"objects": {}, "locations": {}, "scientific": {}}
    positions = {id(view): position for position, view in enumerate(views)}
    if any(
        view._origin is not None and id(view._origin) not in positions for view in views
    ):
        return None
    states = [
        _freeze_view(view, positions.get(id(view._origin)), **dependencies)
        for view in views
    ]
    # Original capability predicates also run on a newly opened literal detail.
    # Keep all retained operation keys for the focal capture, and load unscoped
    # operation payloads only through the complete reader.
    prefix = canonical_json([access._focal_key])[:-1] + ","
    return {
        "focal": access._focal_key,
        "pin": access._focal.pin,
        "snapshot": access._focal.snapshot,
        "data": access._focal.data,
        "captures": sorted(access._captures),
        "inputs": access._inputs,
        "format": owner._session["format"],
        "presentation_metadata": owner._session["presentation_metadata"],
        "capabilities": capabilities,
        "operations": {
            name: {
                key: rows.get(key)
                for key in owner._session[name]
                if key.startswith(prefix)
            }
            for name, rows in operations.items()
        },
        **dependencies,
        "deferred_operations": {
            kind: {
                key: store_operation(_freeze_operation(member, dependencies))
                for key, member in members.items()
            }
            for kind, members in pending.items()
            if members
        },
        "views": states,
    }


def _restore_view(state, origin, explorer, results):
    entries = tuple(_Entry(**record) for record in state["entries"])
    spec = {**state["selection"], "_fields": tuple(state["selection"]["_fields"])}
    selection = AccessSelection(
        _access=explorer.access,
        _entries=entries,
        _scientific=results.get(state["scientific"]),
        **spec,
    )
    return CardView(
        explorer,
        selection,
        tuple(entries[i] for i in state["selected"]),
        _origin=origin,
        **state["flags"],
    )


def _restore_operation(wire, explorer, results):
    access = explorer.access
    # An operation may reuse the site's exact addresses. Check for collisions
    # before adding any immutable records to the shared saved explorer.
    registries = (
        (access._objects, wire["objects"]),
        (access._locations, wire["locations"]),
    )
    for retained, incoming in registries:
        if any(
            canonical_json(retained[key]) != canonical_json(incoming[key])
            for key in retained.keys() & incoming.keys()
        ):
            raise StorageError("The retained site operation changes a saved address.")
    scientific = {
        ref: restore_result(ref, value) for ref, value in wire["scientific"].items()
    }
    for retained, incoming in registries:
        retained.update(
            {key: incoming[key] for key in incoming.keys() - retained.keys()}
        )
    access._metadata_refs.update(
        wire["objects"].keys() - (results.keys() | scientific.keys())
    )
    return _restore_view(wire["view"], None, explorer, {**results, **scientific})


class _OperationViews(dict):
    def __init__(self, views, blocks, fetch, explorer, results):
        super().__init__(views)
        self.blocks, self.fetch = blocks, fetch
        self.explorer, self.results = explorer, results

    def get(self, key, default=None):
        view = super().get(key, default)
        if view is None and key in self.blocks:
            wire = self.fetch(self.blocks[key], packed=True)
            view = self[key] = _restore_operation(wire, self.explorer, self.results)
        return view


def restore(wire, *, fetch=None):
    data = wire["data"]
    positions = {
        name: {item["id"]: i for i, item in enumerate(data[name])}
        for name in _RECORD_STORES
    }
    focal = wire["focal"]
    capture = _Capture(data, wire["snapshot"], wire["pin"], positions)
    access = _access(
        _Captures(wire["captures"], focal, capture),
        wire["inputs"],
        wire["objects"],
        wire["locations"],
        focal,
    )
    explorer = _explorer(
        access,
        {
            "views": {},
            "format": wire["format"],
            "presentation_metadata": wire["presentation_metadata"],
            "_verified_local_capabilities": wire["capabilities"],
            "_verified_local_scope": True,
            **{key: {} for key in wire["operations"]},
        },
    )
    results = {
        ref: restore_result(ref, value) for ref, value in wire["scientific"].items()
    }
    access._metadata_refs.difference_update(results)
    views = {}

    def materialize(index):
        if index in views:
            return views[index]
        state = wire["views"][index]
        origin = materialize(state["origin"]) if state["origin"] is not None else None
        view = _restore_view(state, origin, explorer, results)
        views[index] = view
        return view

    result = [materialize(index) for index in range(len(wire["views"]))]
    for kind, rows in wire["operations"].items():
        members = {
            key: result[index] if index is not None else None
            for key, index in rows.items()
        }
        deferred = wire.get("deferred_operations", {}).get(kind)
        if deferred and fetch is None:
            raise StorageError(
                "The retained site operations need their original cache."
            )
        explorer._session[kind] = (
            _OperationViews(members, deferred, fetch, explorer, results)
            if deferred
            else members
        )
    return result


def site_operation(view, request):
    if not site_view(view):
        return False
    kind = "links" if request["name"] == "related" else "explanations"
    operations = view.explorer._session[kind]
    key = operation_key(view.item(request.get("item_ref")))
    return dict.get(operations, key) is not None or (
        isinstance(operations, _OperationViews) and key in operations.blocks
    )
