"""Compare one captured Card property at two local saves (Forgejo #14)."""

from datetime import date

from sabueso._private.argdigest._shared import revision_selector
from sabueso._private.argdigest.argument.property_name import digest_property_name

from .errors import ArgumentError, StorageError
from .molecular_properties import property_names
from .molecular_query import _properties
from .packets import as_stated
from .relationship_store import make_derivation
from .snapshot import canonical_json, parse_ref

RULE = "stored_property_comparison@1"


def _index(history, selector, cutoff):
    if isinstance(selector, date):
        limit = cutoff(selector)
        for index in reversed(range(len(history))):
            if history[index]["stored_at"] <= limit:
                return index
        return None
    key = "revision" if type(selector) is int else "ref"
    matches = [i for i, row in enumerate(history) if row[key] == selector]
    if not matches:
        raise StorageError(f"{selector!r} is not a saved revision of this Card.")
    if len(matches) > 1:
        raise ArgumentError(
            "This snapshot was saved more than once. Use its revision number."
        )
    return matches[0]


def _select(store, card_id, before, after):
    # Read history once. Even a concurrent later save cannot move these pins.
    history = store.history(card_id)
    if not history:
        raise StorageError(f"No saved Card history for {card_id!r}.")
    if isinstance(before, date) and isinstance(after, date):
        if store._cutoff(before) > store._cutoff(after):
            raise ArgumentError("The before cutoff must not follow the after cutoff.")
    end = len(history) - 1 if after is None else _index(history, after, store._cutoff)
    if before is None:
        start = end - 1 if end is not None and end > 0 else None
    else:
        start = _index(history, before, store._cutoff)
    if start is not None and (end is None or start > end):
        raise ArgumentError("The before revision must not follow the after revision.")
    return tuple(history[i] if i is not None else None for i in (start, end))


def _read(store, row, name):
    if row is None:
        return None, {}
    pin = row["ref"]
    card = store.load(pin)
    answer = card.get(**{name: True}, output="both", source_policy="captured")
    if answer.subject_ref != pin:
        raise StorageError("The property answer does not belong to the saved Card.")
    assertions = {}

    def sources(citations):
        result = []
        for citation in citations:
            key = citation.assertion_id
            statement = card.source_assertion_store.get(key)
            if (
                citation.capture_ref != pin
                or statement is None
                or statement["source"]["name"] != citation.name
                or statement["source"]["record_id"] != citation.record_id
            ):
                raise StorageError("The cited assertion is outside the saved Card.")
            assertions[key] = statement
            ref = f"{pin}#{key}"
            if parse_ref(ref).item_id != key:
                raise StorageError(
                    "Cannot address the cited assertion at its original pin."
                )
            metadata = statement.get("source_metadata") or {}
            result.append(
                {
                    "source_assertion_ref": ref,
                    "source": citation.name,
                    "record": citation.record_id,
                    "field_path": statement["field_path"],
                    "version": statement["source"].get("version"),
                    "entry_revision": metadata.get("entry_revision"),
                    "sequence_version": metadata.get("sequence_version"),
                    "retrieved_at": statement.get("retrieved_at"),
                    "locator": citation.locator,
                    "item_indices": citation.item_indices,
                }
            )
        return result

    return {
        **row,
        "card_type": card.meta.get("entity_type"),
        "value": answer.value,
        "status": answer.status,
        "reason": answer.reason,
        "coverage": answer.coverage,
        "request_gaps": answer.request_gaps,
        "selection_rule": answer.selection_rule,
        "sources": sources(answer.sources),
        "alternatives": [
            {"value": alt.value, "scope": alt.scope, "sources": sources(alt.sources)}
            for alt in answer.alternatives
        ],
    }, assertions


def _assertion_changes(left, right, first, last):
    # An assertion ID can survive changes to the release or native qualifiers.
    updated, retrieval_only = [], []
    for key in sorted(left.keys() & right.keys()):
        a, b = left[key], right[key]
        fields = sorted(
            field
            for field in a.keys() | b.keys()
            if field != "retrieved_at"
            and (
                field not in a
                or field not in b
                or canonical_json(a[field]) != canonical_json(b[field])
            )
        )
        pair = {"before": f"{first}#{key}", "after": f"{last}#{key}"}
        if fields:
            updated.append({**pair, "fields": fields})
        elif a.get("retrieved_at") != b.get("retrieved_at"):
            retrieval_only.append(pair)
    return {
        "only_before": [f"{first}#{key}" for key in sorted(left.keys() - right.keys())],
        "only_after": [f"{last}#{key}" for key in sorted(right.keys() - left.keys())],
        "updated": updated,
        "retrieval_only": retrieval_only,
    }


def _coverage(reading):
    # Source release numbers and row order alone do not change coverage.
    rows = sorted(
        canonical_json({k: v for k, v in row.items() if k != "release"})
        for row in reading["coverage"]
    )
    return reading["status"], reading["reason"], rows


def compare_property(store, card_id, property_name, before, after):
    if not isinstance(card_id, str) or parse_ref(card_id).card_id != card_id:
        raise ArgumentError(
            "Supply a bare Card id and select revisions with before and after."
        )
    name = digest_property_name(property_name)
    before = revision_selector("before", before, None)
    after = revision_selector("after", after, None)
    # The id carries the molecular type even for a cutoff before the first save.
    kind = card_id.split(":", 2)[1]
    (name,) = _properties("cards", property_names("cards", kind), {name: True})
    first, last = _select(store, card_id, before, after)
    a, left = _read(store, first, name)
    b, right = _read(store, last, name)
    result = {
        "rule": make_derivation(
            RULE,
            inputs=[row["ref"] for row in (first, last) if row],
            parameters={
                "property": name,
                "before": first["revision"] if first else None,
                "after": last["revision"] if last else None,
                "source_policy": "captured",
            },
        ),
        "card_id": card_id,
        "property": name,
        "before": a,
        "after": b,
        "value_changed": None,
        "coverage_changed": None,
        "assertions_changed": None,
        "assertion_changes": None,
        "reason": None,
    }
    if a is None or b is None:
        result["reason"] = (
            "nothing_stored_by_then"
            if before is not None or b is None
            else "no_previous_revision"
        )
        return result
    if a["card_type"] != b["card_type"]:
        raise StorageError("Revisions of different molecular types cannot be compared.")
    if a["status"] == b["status"] == "known":
        result["value_changed"] = canonical_json(
            as_stated(a["value"])
        ) != canonical_json(as_stated(b["value"]))
    else:
        result["reason"] = "two_known_values_required"
    result["coverage_changed"] = _coverage(a) != _coverage(b)
    changes = _assertion_changes(left, right, a["ref"], b["ref"])
    result["assertion_changes"] = changes
    result["assertions_changed"] = any(
        changes[k] for k in ("only_before", "only_after", "updated")
    )
    return result
