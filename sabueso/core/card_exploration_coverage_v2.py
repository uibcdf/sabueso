"""Independent expectations for the December protein coverage catalogue.

Reuse the frozen v1 rows, support and explanation format. Only the four new
source areas and explicit limits on selected assertions extend the snapshot.
A retained catalogue chooses a verifier, never which individual rows to admit.
"""

from .card_exploration_coverage_v1 import (
    _ENRICHMENTS,
    _explain_captured,
    _v1_enrichment_row,
    _v1_knowledge_state,
)
from .errors import StorageError

_ADDITIONS = (
    ("annotations.enzyme_modulators", "BRENDA"),
    ("annotations.q_biolip_sites", "Q-BioLiP"),
    ("annotations.road_sites", "ROAD"),
    ("annotations.enzyme_kinetics", "SABIO-RK"),
)
_FIRST_LATER = next(
    i for i, (_, source, _) in enumerate(_ENRICHMENTS) if source == "PHI-base"
)
_LATER = {(a, s) for a, s, _ in _ENRICHMENTS[_FIRST_LATER:]}


def _extended(original):
    rows = original.get("rows") if isinstance(original, dict) else None
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise StorageError("Malformed saved knowledge-state catalogue.")
    return any((row.get("area"), row.get("source")) in _ADDITIONS for row in rows)


def _selected_limits(card, row, basis):
    # Inspect only the assertions selected for this exact field and source.
    for flag, reason in (
        ("truncated", "truncated_for"),
        ("unassigned_sites", "incomplete_for"),
    ):
        subjects = set()
        for key in basis["source_assertion_ids"]:
            record = card.source_assertion_store.get(key)
            metadata = record.get("source_metadata")
            if isinstance(metadata, dict) and metadata.get(flag) is True:
                subjects.add(record.get("subject_ref") or key)
        if subjects:
            row["basis"][reason] = sorted(subjects)
            if row["state"] != "conflicting":
                row["state"] = "partial"


def _snapshot(card, *, extended=True, reader=_v1_knowledge_state):
    inputs = []
    state = reader(card, _support=inputs)
    rows = state["rows"]
    for row, basis in zip(rows, inputs):
        if basis["basis"] == "selected_field":
            _selected_limits(card, row, basis)
    if not extended or card.meta.get("entity_type") != "protein":
        return state, inputs
    # The new requests follow InterPro and precede PHI-base. Selected fields
    # may suppress either neighbour or one of the new request rows.
    seen = {(r["area"], r["source"]) for r in rows}
    at = next(
        (
            i
            for i, (row, basis) in enumerate(zip(rows, inputs))
            if basis["basis"] == "enrichment_reports"
            and (row["area"], row["source"]) in _LATER
        ),
        len(rows),
    )
    reports = card.quality.get("enrichments") or []
    for area, source in _ADDITIONS:
        if (area, source) in seen:
            continue
        indexes = [
            i for i, record in enumerate(reports) if record.get("source") == source
        ]
        rows.insert(at, _v1_enrichment_row(area, source, [reports[i] for i in indexes]))
        inputs.insert(
            at,
            {
                "basis": "enrichment_reports",
                "match": {"source": source},
                "enrichment_indexes": indexes,
            },
        )
        at += 1
    return state, inputs


def expected_state(card, original):
    return _snapshot(card, extended=_extended(original))[0]


def expected_explanation(card, area, source):
    state, inputs = _snapshot(card)
    return _explain_captured(card, card.pinned_ref(), state, inputs, area, source)


def comparison_capture(original):
    """Require the same frozen catalogue on both sides of the comparison."""
    from ._knowledge_comparison_history_v1.adapter import CapturedKnowledge
    from ._knowledge_comparison_history_v1.knowledge_state import knowledge_state

    extended = True
    if original is not None:
        states = original["native_payload"].get("state_inputs")
        if not isinstance(states, list) or len(states) != 2:
            raise StorageError("Expected two saved knowledge-state inputs.")
        extended = any(_extended(state) for state in states)

    class CapturedProtein(CapturedKnowledge):
        def knowledge_state(self):
            return _snapshot(self, extended=extended, reader=knowledge_state)[0]

    return CapturedProtein
