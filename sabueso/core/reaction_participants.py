"""Read side memberships in the context of the exact UniProt assertion."""

from copy import deepcopy
from dataclasses import replace

from sabueso.mappings.rhea import links, matches, project

from .entities import _subject_ref
from .errors import ConnectorError, StorageError
from .ligand_report import _original
from .molecular_properties import _add_support, _annotation_answer, _assertions

RULE = "uniprot_rhea_participants@1"


def _retained(card, record, contexts):
    ids = record.get("source_assertion_ids") or []
    fact = _original(card, ids[0], "reaction") if len(ids) == 1 else None
    identifier = record["identifier"]
    if (
        not contexts
        or not fact
        or fact["source"]["name"] != "Rhea"
        or "RHEA:" + fact["source"]["record_id"] != identifier
        or fact["subject_ref"] != identifier.lower()
        or (fact.get("source_metadata") or {}).get("release") != record.get("version")
    ):
        raise StorageError(
            "Missing or inconsistent support for a retained Rhea reaction."
        )
    try:
        reaction = project(fact["asserted_value"], identifier)
    except ConnectorError as exc:
        raise StorageError("Invalid retained Rhea reaction.") from exc
    if (
        not reaction
        or len(reaction["participants"]) != record.get("count")
        or not all(matches(link, reaction) for link in contexts)
    ):
        raise StorageError("Retained Rhea reaction disagrees with its UniProt context.")
    return reaction


def read(card, pin, *, cite):
    """Resolve both ends from original assertions, without fetching participants."""
    records = {}
    for row in card.quality.get("enrichments", ()):
        if row.get("source") != "Rhea":
            continue
        identifier = row.get("identifier")
        if not identifier or identifier in records:
            raise StorageError("Missing or repeated Rhea request identifier.")
        records[identifier] = row
    items, support = [], {}
    missing = False
    if records:
        node = card.get("annotations.catalytic_activity") or {}
        facts = _assertions(
            card.source_assertion_store, node.get("source_assertion_ids", ())
        )
        refs = links(facts, _subject_ref(card))
        reactions = {
            key: _retained(card, row, refs.get(key))
            for key, row in records.items()
            if row["status"] == "added"
        }
        for key, contexts in refs.items():
            if key not in reactions:
                missing |= records.get(key, {}).get("status") != "not_found"
                continue
            reaction = reactions[key]
            for link in contexts:
                ids = [link["assertion_id"], *records[key]["source_assertion_ids"]]
                for participant in reaction["participants"]:
                    _add_support(support, ids, len(items))
                    items.append(
                        {
                            **participant,
                            "rhea_id": key,
                            "master_id": reaction["master_id"],
                            "direction": reaction["direction"],
                            "equation": reaction["equation"],
                            "reference": "reaction"
                            if link["direction"] is None
                            else "physiological_reaction",
                            "molecule": link["molecule"],
                            "ec_number": link["ec_number"],
                            "eco": deepcopy(link["eco"]),
                            "source_assertion_ids": ids.copy(),
                            "rule": RULE,
                        }
                    )
    answer = _annotation_answer(card, pin, items, support, ("reaction",), cite=cite)
    if items and missing:
        return replace(answer, status="partial")
    return answer
