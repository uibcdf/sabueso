"""Optional Recorda boundaries and bounded projections of Sabueso decisions."""

from contextvars import ContextVar
from functools import wraps
from sys import modules

from depdigest import dep_digest

from .errors import LibraryNotFoundError, StorageError

PROFILE = "scientific_analysis"
_outputs = ContextVar("sabueso_recorda_outputs", default=None)
_ROWS = 16
_INDICES = 32


@dep_digest("recorda")
def _require_recorda():
    import recorda

    if not callable(getattr(recorda, "call", None)):
        raise LibraryNotFoundError(
            "return_recorda requires Recorda with its per-call recording API.",
            library="recorda",
        )
    return recorda


def recorded_operation(name):
    """Wrap argument validation and execution in the same scientific operation."""

    def decorate(function):
        @wraps(function)
        def recorded(*args, **kwargs):
            requested = kwargs.get("return_recorda", False)
            if type(requested) is not bool:
                from sabueso._private.argdigest.argument.return_recorda import (
                    digest_return_recorda,
                )

                digest_return_recorda(requested, caller=name)
            provider = _require_recorda() if requested else modules.get("recorda")
            call = getattr(provider, "call", None)
            if not callable(call):
                return function(*args, **kwargs)
            with call(name, profile=PROFILE, return_recorda=requested) as run:
                token = _outputs.set(run if run.captures_outputs else None)
                try:
                    value = function(*args, **kwargs)
                finally:
                    _outputs.reset(token)
            return run.result(value)

        return recorded

    return decorate


def record_output(name, project, *args):
    run = _outputs.get()
    if run is not None:
        run.output(name, project(*args), structured=True)


def _sample(rows, project=None, limit=_ROWS):
    sample = rows[:limit]
    return {
        "items": list(sample) if project is None else list(map(project, sample)),
        "count": len(rows),
    }


def _fields(row, *keys):
    return {key: row[key] for key in keys if key in row}


def _decision_source(row):
    source = _fields(
        row, "name", "record", "release", "version", "retrieved_at", "input_sha256"
    )
    if "records" in row:
        source["records"] = _sample(row["records"])
    if "outcome" in row:
        # Some source adapters append exception text after the outcome code.
        source["outcome"] = row["outcome"].partition(":")[0]
    return source


def _acquisition(row):
    return {
        **_fields(row, "id", "source", "operation", "outcome"),
        "version": (row.get("source_version") or {}).get("value"),
        "response_sha256": (row.get("response_identity") or {}).get("hash"),
    }


def resolution_summary(card, resolution):
    """Reference the chosen Card and original resolution without copying payloads."""
    decision = resolution.decision
    trace = resolution.acquisition_trace or {}
    return {
        "status": resolution.status,
        "entity_ref": resolution.entity_ref,
        "card_id": card.id if card is not None else None,
        "card_ref": trace.get("card_ref"),
        "route": _fields(decision.get("route", {}), "entity_type", "tool", "basis"),
        "rules": _sample(decision.get("rules", [])),
        "policy": resolution.policy,
        "candidates": _sample(
            resolution.candidates or decision.get("candidates", []),
            lambda row: row if isinstance(row, str) else row.get("entity_ref"),
        ),
        "sources": _sample(decision.get("sources", []), _decision_source),
        "identity_assertions": _sample(
            resolution.source_assertions, lambda row: row["id"]
        ),
        "acquisition_trace_id": trace.get("id"),
        "acquisitions": _sample(trace.get("records", []), _acquisition),
    }


def _citation(source):
    return {
        "name": source.name,
        "record_id": source.record_id,
        "revision": source.revision,
        "assertion_id": source.assertion_id,
        "capture_ref": source.capture_ref,
    }


def _group(row):
    return {
        **_fields(row, "assembly_id", "assembly_ref", "status", "reason"),
        "molecule_indices": _sample(row["molecule_indices"], int, _INDICES),
    }


def _assembly(row):
    return {
        **_fields(row, "assembly_id", "assembly_ref", "status", "reason"),
        "source_assertion_ids": _sample(row.get("source_assertion_ids", [])),
    }


def match_summary(
    card, subject_ref, state, rule, status, reason, sources, details, deposited
):
    """Project the methods that ran, the chosen match and its consulted support."""
    sequence = details.get("sequence")
    reference = sequence.get("reference", {}) if sequence is not None else {}
    card_ref = subject_ref or reference.get("card_ref")
    if card_ref is None and card.id:
        try:
            card_ref = card.pinned_ref()
        except (StorageError, TypeError, ValueError):
            # A Card the native value mode can read may be impossible to serialize.
            card_ref = None
    attempts = []
    if deposited is not None:
        attempts.append({"method": "deposited", **deposited})
    if sequence is not None:
        attempts.append(
            {
                "method": "sequence",
                **_fields(sequence, "rule", "status", "reason", "criteria"),
                "reference": _fields(reference, "accession", "card_ref"),
                "sequence_versions": _sample(reference.get("sequence_versions", [])),
                "copies": _sample(sequence["copies"], _group),
            }
        )
    return {
        "card_id": card.id,
        "card_ref": card_ref,
        "status": status,
        "reason": reason,
        "oligomeric_state": state,
        "match_by": details["match_by"],
        "selection_rule": rule,
        "attempts": attempts,
        **_fields(
            details,
            "structure_ref",
            "entry_tile_ref",
            "entry_revision",
            "coordinate_rule",
            "coordinate_sha256",
        ),
        "groups": _sample(details["matches"], _group),
        "assemblies": _sample(details["assemblies"], _assembly),
        "sources": _sample(sources, _citation),
        "references": _sample(
            details["references"], lambda row: _fields(row, "structure_ref", "status")
        ),
        "unexamined_references": _sample(details.get("unexamined_references", [])),
        "competing_assignments": _sample(
            details.get("deposited_assignments", []),
            lambda row: {
                "identifier": row["identifier"],
                "copies": _sample(row["copies"], _group, 2),
            },
        ),
    }
