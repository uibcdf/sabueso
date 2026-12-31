"""Reverse activity lookups. Target records, including non-proteins, retain their scope."""

from copy import deepcopy
from dataclasses import dataclass, replace
from hashlib import sha256

from .molecular_properties import PROPERTIES, PropertyAnswer, SourceCitation
from .snapshot import canonical_json

RULE = "tested_targets@1"


@dataclass(frozen=True)
class ChEMBLSearch:
    """Explicit acquisition, with an optional injected client."""

    client: object = None


def _captured(card, targets, cite):
    rows, sources, coverage = [], [], []
    by_pin = {}
    skipped = []
    targets.validate_entity_inventory()
    for member, protein in enumerate(targets.cards):
        if protein.meta.get("entity_type") != "protein":
            skipped.append(
                {
                    "member_index": member,
                    "card_type": protein.meta.get("entity_type"),
                    "ref": protein.pinned_ref(),
                }
            )
            continue
        pin = protein.pinned_ref()
        if pin not in by_pin:
            by_pin[pin] = protein.get(
                ligand=card, ligand_measurements=True, output="both"
            )
        answer = deepcopy(by_pin[pin])
        coverage.append(
            {
                "source": "target_deck",
                "area": "relationships.has_bioactivity",
                "member_index": member,
                "target_ref": answer.subject_ref,
                "state": answer.status,
                "reason": answer.reason,
                "coverage": answer.coverage,
                "request_gaps": list(answer.request_gaps),
                "selection": answer.binding,
            }
        )
        if not answer.value:
            continue
        if cite:
            sources.extend(
                replace(s, item_indices=(len(rows),)) for s in answer.sources
            )
        rows.append(
            {
                "target_id": protein.id,
                "target_ref": answer.subject_ref,
                "member_index": member,
                "measurements": answer.value,
            }
        )
    incomplete = any(r["state"] not in {"known", "not_stated"} for r in coverage)
    return PropertyAnswer(
        rows,
        sources,
        "partial" if incomplete else "known" if rows else "not_stated",
        coverage=coverage,
        binding={
            "target_deck_snapshot": targets.snapshot_id(),
            "target_scope": {
                "protein_members": len(coverage),
                "distinct_protein_pins": len(by_pin),
                "excluded_members": skipped,
            },
        },
        selection_rule="tested_targets@2",
        reason=None if rows else "no_matching_target_in_deck",
    )


def read(card, pin, *, cite, client=None):
    """Only query ChEMBL with an exact, supported tested-form ID."""
    from sabueso.tools.db import chembl

    from .deck import Deck
    from .direct_query_protein import read_source
    from .ligand_report import _identity_links

    if client is None:
        return PropertyAnswer(
            status="not_queried", reason="tested_targets_require_scope"
        )
    if isinstance(client, Deck):
        if not _identity_links(Deck([card]), include_bindingdb=True):
            return PropertyAnswer(
                status="unassigned", reason="tested_form_not_verified"
            )
        return _captured(card, client, cite)
    identifier = PROPERTIES["chembl_id"].reader(card, pin, cite=True)
    key = identifier.value
    if (
        identifier.status != "known"
        or not identifier.sources
        or f"chembl:{key}" not in _identity_links(Deck([card]))
    ):
        return PropertyAnswer(
            status="conflicting"
            if identifier.status == "conflicting"
            else "unassigned",
            reason="tested_form_not_verified",
        )
    result = read_source(chembl.get_molecule_activities, key, client=client.client)
    if isinstance(result, PropertyAnswer):
        return result
    # The detached observation includes its own original assertion. Its capture
    # reference identifies the activity response, never the input Card's state.
    native = result["record"]
    digest = sha256(
        canonical_json([result["query"], result["version"], native]).encode()
    ).hexdigest()
    ref = f"chembl:{key}:activities@sha256:{digest}"
    groups, sources = {}, []
    missing = any(result["missing_context"].values())
    for observation in result["observations"]:
        target = observation["target_id"]
        fact = observation["assertion"]
        # Keep unassigned measurements apart even if they share a name.
        group = groups.setdefault(
            target or ("unassigned", observation["activity_id"]),
            {"target_id": target, "measurements": [], "index": len(groups)},
        )
        missing |= not target
        group["measurements"].append(
            {
                **observation,
                "assay": native["assays"].get(observation["assay_id"]),
                "document": native["documents"].get(observation["document_id"]),
            }
        )
        if cite:
            sources.append(
                SourceCitation(
                    "ChEMBL",
                    fact["source"]["record_id"],
                    fact["id"],
                    ref,
                    fact["source_metadata"]["record_path"],
                    result["version"],
                    (group["index"],),
                )
            )
    state = (
        "partial"
        if result["truncated"] or missing
        else "known"
        if groups
        else "not_stated"
    )
    return PropertyAnswer(
        list(groups.values()),
        sources + identifier.sources if cite else [],
        status=state,
        selection_rule=RULE,
        coverage=[
            {
                "source": "ChEMBL",
                "area": "molecule_activities",
                "state": state,
                "total_count": native["total_count"],
                "truncated": result["truncated"],
                "missing_context": result["missing_context"],
            }
        ],
        binding={
            "tested_form": f"chembl:{key}",
            "activity_capture": ref,
            "activity_query": result["query"],
            "activity_version": result["version"],
            "retrieved_at": result["retrieved_at"],
        },
    )
