"""Calendar-day selection from a provider's verified, ordered audit rows."""

from copy import deepcopy

from sabueso.core.errors import (
    ConnectorError,
    NotArchivedError,
    OfflineError,
    RecordNotFoundError,
)


def select_as_of(history, *, rule, query, basis, read_entry, previous=None):
    """Select by inclusive release day. Availability cannot change that choice."""
    day = query["as_of"]
    count = sum(row["revision_date"] <= day for row in history)
    selected = history[count - 1] if count else None
    following = history[count] if count < len(history) else None
    if selected is None:
        coverage = "before_history"
    elif selected["revision_date"] == day:
        coverage = "on_revision_date"
    elif day <= selected.get("last_release_date", selected["revision_date"]):
        coverage = "within_release_span"
    elif following is not None:
        coverage = "between_revisions"
    else:
        coverage = "last_recorded"

    report = {
        "rule": rule,
        "query": query,
        "basis": basis,
        "coverage": coverage,
        "revision": deepcopy(selected),
        "next_revision": deepcopy(following),
        "file_status": "not_applicable" if selected is None else "not_requested",
        "entry": None,
    }
    if selected is None or not query["include_entry"]:
        return report

    # Two cutoffs in one comparison can select the very same file, including
    # a previously observed 404. Keep their dates and coverage independent.
    if (
        previous is not None
        and previous["rule"] == rule
        and previous["basis"] == basis
        and previous["revision"] == selected
        and previous["file_status"] in ("verified", "not_found", "unavailable")
    ):
        report.update(
            file_status=previous["file_status"], entry=deepcopy(previous["entry"])
        )
        return report

    try:
        entry = read_entry(count - 1)
    except RecordNotFoundError:
        report["file_status"] = "not_found"
        return report
    except ConnectorError as exc:
        if getattr(exc, "acquisition_outcome", None) == "unavailable":
            report["file_status"] = "unavailable"
            return report
        report["file_status"] = (
            "not_queried"
            if isinstance(exc, (NotArchivedError, OfflineError))
            else "failed"
        )
        exc.revision_selection = report
        raise
    report.update(file_status="verified", entry=entry)
    return report


def compare_readings(first, last, *, rule, query):
    """Compare two readings within the days covered by one source history."""
    reason = None
    if any(
        side["coverage"] in ("before_history", "last_recorded")
        for side in (first, last)
    ):
        reason = "date_outside_history"
    elif first["status"] != "known" or last["status"] != "known":
        reason = "two_known_values_required"
    return {
        "rule": rule,
        "query": query,
        "before": first,
        "after": last,
        "value_changed": first["value"] != last["value"] if reason is None else None,
        "reason": reason,
    }
