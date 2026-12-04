"""Original Explorer readings of the versioned ligand investigation flag rules."""

from dataclasses import replace

from . import ligand_investigation
from .card_access import _handle
from .card_exploration_history import _HistoricalInput, _require_matches, _rule
from .card_exploration_sites import ADAPTER, TOPIC
from .errors import ArgumentError, StorageError
from .snapshot import canonical_json, digest

FORMAT = "sabueso.card_exploration@37"
READING = "ligand_site_investigation_reading@1"
VERIFIER = "ligand_site_investigation_binding@1"
CROSSING_FORMAT = "sabueso.card_exploration@38"
CROSSING_READING = "ligand_crossing_investigation_reading@1"
CROSSING_VERIFIER = "ligand_crossing_investigation_binding@1"
INSTANCE_FORMAT = "sabueso.card_exploration@39"
INSTANCE_SITE_READING = "ligand_site_investigation_reading@2"
INSTANCE_CROSSING_READING = "ligand_crossing_investigation_reading@2"
INSTANCE_VERIFIER = "ligand_instance_investigation_binding@1"
ENVELOPES = {
    FORMAT: VERIFIER,
    CROSSING_FORMAT: CROSSING_VERIFIER,
    INSTANCE_FORMAT: INSTANCE_VERIFIER,
}
SITE_READINGS = {
    ligand_investigation.RULE: READING,
    ligand_investigation.INSTANCE_RULE: INSTANCE_SITE_READING,
}
CROSSING_READINGS = {
    ligand_investigation.RULE: CROSSING_READING,
    ligand_investigation.INSTANCE_RULE: INSTANCE_CROSSING_READING,
}
READING_RULES = {
    reading: rule
    for readings in (SITE_READINGS, CROSSING_READINGS)
    for rule, reading in readings.items()
}
TITLE = "Ligand investigation declarations"


def options_for_reading(options):
    if (
        not isinstance(options, dict)
        or set(options) != {"investigation_flag_rule"}
        or options["investigation_flag_rule"] is None
    ):
        raise ArgumentError(
            f"{TOPIC} requires an explicit investigation_flag_rule when options are supplied."
        )
    return ligand_investigation.validate_rule(options["investigation_flag_rule"])


def _payload(capture, location, comparison, rule):
    card = _HistoricalInput(capture)
    declarations = ligand_investigation.declarations_by_component(card, rule=rule)
    return {
        "format": SITE_READINGS[rule],
        "comparison_location": location,
        "investigation_flag_aggregation": ligand_investigation.derivation(
            card, rule=rule
        ),
        "items": {
            item["relationship_id"]: {
                "ligand_ref": item["ligand_ref"],
                "investigation_flags": ligand_investigation.summarize(
                    declarations, [item["ligand_ref"]]
                ),
            }
            for item in comparison.get("items", ())
        },
    }


def _target(view):
    access = view._explorer.access
    return access._resolve(view._selection._target["location"])[1]


def live_reading(explorer, options, *, comparison=None):
    rule = options_for_reading(options)
    if explorer.profile != "protein" or not explorer.access._focal.pin:
        raise ArgumentError(
            "Ligand investigation declarations require a pinned protein Card."
        )
    if comparison is None:
        comparison = explorer._topic(TOPIC)
    payload = _payload(
        explorer.access._focal, _target(comparison), comparison.native_payload, rule
    )
    return explorer._metadata(payload, TITLE, comparison)


def saved_reading(explorer, options, *, comparison=None):
    from .card_exploration_storage import not_saved

    rule = options_for_reading(options)
    for original in explorer._session.get("ligand_investigation_readings", ()):
        if (
            original.explorer.access._focal_key == explorer.access._focal_key
            and original.native_payload["format"] == SITE_READINGS[rule]
        ):
            if comparison is not None:
                if original.back().view_ref == comparison.view_ref:
                    return replace(original, _explorer=explorer, _origin=comparison)
                continue
            if explorer._origin is None:
                return original
            comparison = replace(
                original.back(), _explorer=explorer, _origin=explorer._origin
            )
            return replace(original, _explorer=explorer, _origin=comparison)
    return not_saved(
        explorer,
        "The selected investigation flag reading was not retained.",
        comparison,
    )


def _original_comparison(view):
    return (
        view._record_panel == TOPIC
        and view._selection._scientific is None
        and view._selected == view._selection._entries
        and view._display_request is None
        and view.request is None
        and view.presentation == "table"
    )


def site_reading(view, rule):
    if not _original_comparison(view):
        raise ArgumentError("Open the complete original ligand-site comparison.")
    explorer = view._explorer
    options = {"investigation_flag_rule": rule}
    reading = saved_reading if explorer.mode == "saved" else live_reading
    return reading(explorer, options, comparison=view)


def _crossing_binding(view):
    from .card_exploration_molecule_activity import LINK_RULE, crossing_binding

    context = view._context_override or {}
    if (
        context.get("adapter") == LINK_RULE
        and context.get("activity_context") == "native_ligand_crossing"
        and view._selected == view._selection._entries
        and view._display_request is None
        and view._origin is not None
        and view._origin._link_panel
    ):
        return crossing_binding(view)
    return None


def _crossing_payload(access, ref, binding, rule):
    from ._molecule_activity_history_v1.ligands import _records

    location = binding["location"]
    native = access._resolve(location)[0]
    target = _HistoricalInput(access._captures[binding["target_card_ref"]])
    declarations = ligand_investigation.declarations_by_component(target, rule=rule)
    pins = native["deck"]["card_refs"]
    original = {item["crossing_inputs"]["deck_index"]: item for item in native["items"]}
    items = []
    for index, pin in enumerate(pins):
        member = _HistoricalInput(access._captures[pin])
        if member.id != native["molecule_ref"]:
            continue
        records = sorted(
            ref for ref in _records(member) if ref.startswith("pdb.ligand:")
        )
        groups = ligand_investigation.summarize(declarations, records)
        prior = original.get(index)
        # Biological activity, excluded measurements and site declarations keep
        # an occurrence in scope even without an admitted structure declaration.
        if not groups and not (
            prior
            and (
                prior["item"]["bioactivity"]
                or prior["item"]["excluded_measurements"]
                or prior["item"]["sites"]
            )
        ):
            continue
        items.append(
            {
                "deck_index": index,
                "molecule_card_ref": pin,
                "ccd_records": records,
                "investigation_flags": groups,
                "structures_of_interest": [
                    structure
                    for structure, group in groups.items()
                    if group["value"] is True
                ],
            }
        )
    return {
        "format": CROSSING_READINGS[rule],
        "crossing_location": location,
        "crossing_ref": ref,
        "investigation_flag_aggregation": ligand_investigation.derivation(
            target, *pins, rule=rule
        ),
        "items": items,
    }


def crossing_reading(view, rule):
    from .card_exploration_storage import not_saved

    if ligand_investigation.validate_rule(rule) is None:
        raise ArgumentError("Select an explicit investigation_flag_rule.")
    binding = _crossing_binding(view)
    if binding is None:
        raise ArgumentError(
            "Open an original molecule–target crossing before selecting this rule."
        )
    explorer = view._explorer
    ref = _handle("MX_", binding)
    if explorer.mode == "saved":
        for original in explorer._session.get("ligand_investigation_readings", ()):
            payload = original.native_payload
            if (
                payload["format"] == CROSSING_READINGS[rule]
                and payload["crossing_ref"] == ref
                and original.back().view_ref == view.view_ref
            ):
                if original.back() is view:
                    return original
                return replace(original, _explorer=explorer, _origin=view)
        return not_saved(
            explorer, "The selected investigation flag reading was not retained.", view
        )
    payload = _crossing_payload(explorer.access, ref, binding, rule)
    return explorer._metadata(payload, TITLE, view)


def marked_objects(bundle):
    return {
        ref: value
        for ref, value in bundle["objects"].items()
        if isinstance(value, dict)
        and isinstance(value.get("format"), str)
        and value["format"] in READING_RULES
    }


def envelope_format(readings):
    formats = {value["format"] for value in readings.values()}
    if formats & {INSTANCE_SITE_READING, INSTANCE_CROSSING_READING}:
        return INSTANCE_FORMAT
    if CROSSING_READING in formats:
        return CROSSING_FORMAT
    return FORMAT if READING in formats else None


def wrap(payload, format):
    return {"format": format, "verifier": ENVELOPES[format], "payload": payload}


def unwrap(bundle, expected_digest):
    payload = bundle.get("payload")
    if (
        set(bundle) != {"format", "verifier", "payload", "digests", "bundle_digest"}
        or bundle["verifier"] != ENVELOPES[bundle["format"]]
        or not isinstance(payload, dict)
        or not isinstance(payload.get("format"), str)
        or payload["format"] in ENVELOPES
    ):
        raise StorageError("Unsupported ligand investigation reading envelope.")
    members = {
        key: digest(canonical_json(value))
        for key, value in bundle.items()
        if key not in ("digests", "bundle_digest")
    }
    actual = digest(
        canonical_json(
            {key: val for key, val in bundle.items() if key != "bundle_digest"}
        )
    )
    if (
        members != bundle["digests"]
        or actual != bundle["bundle_digest"]
        or (expected_digest is not None and actual != expected_digest)
    ):
        raise StorageError("Ligand investigation reading envelope digest differs.")
    return payload, {
        "storage_format": bundle["format"],
        "physical_bundle_digest": actual,
        "payload_storage_format": payload["format"],
        "payload_bundle_digest": payload.get("bundle_digest"),
        "independent_expected_digest": expected_digest is not None,
        "ligand_investigation_verifier": bundle["verifier"],
    }


def _expected_object(bundle, accesses, value):
    rule = READING_RULES[value["format"]]
    if value["format"] in SITE_READINGS.values():
        location = value["comparison_location"]
        ref = location["result_ref"]
        focal = bundle["scientific_results"][ref]["focal"]
        access = accesses[focal]
        wire, full = access._resolve(location)
        if full["segments"] or wire["context"]["adapter"] != ADAPTER:
            raise StorageError(
                "Ligand investigation reading lacks its original comparison."
            )
        return _payload(access._focal, full, wire["native_payload"], rule)

    ref = value["crossing_ref"]
    crossing = bundle.get("molecule_activity_crossings", {}).get(ref)
    if crossing is None:
        raise StorageError(
            "Ligand investigation reading lacks its verified original crossing."
        )
    return _crossing_payload(accesses[crossing["focal"]], ref, crossing, rule)


def verify_objects(bundle, accesses, readings):
    for value in readings.values():
        expected = _expected_object(bundle, accesses, value)
        rule = expected["investigation_flag_aggregation"]
        expected["investigation_flag_aggregation"] = _rule(
            rule["rule"], rule["inputs"], rule["parameters"]
        )
        _require_matches(value, expected, "ligand investigation declarations")


def _matches_origin(view, value):
    origin = view._origin
    if (
        origin is None
        or origin._explorer.access._focal_key != view.explorer.access._focal_key
    ):
        return False
    if value["format"] in CROSSING_READINGS.values():
        binding = _crossing_binding(origin)
        return binding is not None and _handle("MX_", binding) == value["crossing_ref"]
    return (
        _original_comparison(origin)
        and _target(origin) == value["comparison_location"]
        and origin.context["card_ref"]
        in value["investigation_flag_aggregation"]["inputs"]
    )


def verify_navigation(readings, nodes):
    originals = {}
    for view in nodes.values():
        if view._context_only or view._display_request is not None:
            continue
        if view._selection._target["location"].get("kind") not in ("result", "lookup"):
            continue
        target = _target(view)
        ref = target.get("result_ref")
        if ref in readings and not target["segments"]:
            if not _matches_origin(view, readings[ref]):
                role = (
                    "comparison"
                    if readings[ref]["format"] in SITE_READINGS.values()
                    else "crossing"
                )
                raise StorageError(
                    f"Ligand investigation reading lost its original {role} trail."
                )
            originals[ref] = view
    if originals.keys() != readings.keys():
        raise StorageError("Missing original ligand investigation navigation.")
    return tuple(originals.values())
