"""Read the two sides of an explicit SIGNOR statement on its native axes."""

from sabueso.mappings.signor import FIELD, ORGANISMS, project_occurrence

from .entities import _subject_ref
from .ligand_report import _original
from .ligand_site_scope import equal
from .molecular_properties import (
    PROPERTIES,
    PropertyAnswer,
    _citations,
    _coverage,
    _missing,
)

RELATIONS = "signor_regulatory_relations@1"
REGULATORS = "signor_activity_regulators@1"
ACTIVITY = {"up-regulates activity", "down-regulates activity"}


def _matches(participant, accession):
    return (
        participant["database"] == "UNIPROT"
        and participant["type"] == "protein"
        and participant["id"] == accession
    )


def _scope(row, accession):
    incoming = _matches(row["target"], accession)
    outgoing = _matches(row["regulator"], accession)
    if not (incoming or outgoing):
        return None
    taxon = row["taxon_id"]
    context = {
        str(row["requested_organism"]): "matching_taxon",
        "-1": "in_vitro",
        "": "unspecified",
    }.get(taxon, "other_taxon")
    return {
        "query_role": "both"
        if incoming and outgoing
        else "target"
        if incoming
        else "regulator",
        "taxon_context": context,
    }


def read(card, pin, *, cite, activity_only):
    """Filter only on structured fields and cite each occurrence independently."""
    coverage = _coverage(card, (FIELD,))
    node = card.get(FIELD)
    received = [
        report
        for report in card.quality.get("enrichments", ())
        if report.get("source") == "SIGNOR" and report.get("status") == "added"
    ]
    if node is None and not received:
        return _missing(coverage, (FIELD,), collection=True)
    taxon = PROPERTIES["taxon_id"].reader(card, pin, cite=False)
    subject = _subject_ref(card)
    values = node.get("value") if isinstance(node, dict) else None
    ids = node.get("source_assertion_ids") if isinstance(node, dict) else None
    if (
        not subject
        or not subject.startswith("uniprot:")
        or taxon.status != "known"
        or taxon.value not in ORGANISMS
        or len(received) != 1
        or subject != f"uniprot:{received[0].get('identifier')}"
        or not equal(received[0].get("requested_organism"), taxon.value)
        or type(received[0].get("count")) is not int
        or received[0]["count"] <= 0
        or received[0].get("truncated") is not False
        or not isinstance(values, list)
        or not values
        or not isinstance(ids, list)
    ):
        return PropertyAnswer(
            status="unavailable", reason="unsupported_source_value", coverage=coverage
        )
    accession = subject.split(":", 1)[1]
    rows, support = [], {}
    checked = 0
    for index, (item, key) in enumerate(zip(values, ids)):
        fact = _original(card, key, FIELD) if isinstance(key, str) else None
        if not fact:
            continue
        row = project_occurrence(
            fact, accession, taxon.value, index, received[0].get("checksum")
        )
        if (
            not row
            or not equal(row, item)
            or not equal(row, fact.get("normalized_value"))
        ):
            continue
        scope = _scope(row, accession)
        if not scope:
            continue
        checked += 1
        if activity_only and (
            scope["query_role"] == "regulator"
            or scope["taxon_context"] != "matching_taxon"
            or row["effect"] not in ACTIVITY
        ):
            continue
        support[key] = [len(rows)]
        rows.append({**row, **scope, "source_assertion_ids": [key]})
    complete = checked == len(values) == len(ids) == received[0]["count"]
    status = "known" if rows else "not_stated"
    if not complete:
        status = "partial" if rows else "unavailable"
    return PropertyAnswer(
        rows if complete or rows else None,
        _citations(card.source_assertion_store, support, pin) if cite else [],
        status=status,
        reason=None if complete else "support_not_recorded",
        coverage=coverage,
        selection_rule=REGULATORS if activity_only else RELATIONS,
    )
