"""Read activity statements and experimental context without assigning an effect."""

from dataclasses import replace

from .molecular_properties import (
    PropertyAnswer,
    _activity_regulation,
    _regulatory_relations,
)

RULE = "protein_enzyme_activity@1"
WITH_SIGNOR = "protein_enzyme_activity@2"
KEY = "enzyme_activity"
CATEGORY_SECTIONS = {
    "regulation": "activity_regulation",
    "activity_regulator": "activity_regulators",
    "inhibitor": "ligand_effects",
    "activator": "ligand_effects",
    "mutation": "mutation_effects",
    "kinetics": "kinetic_participants",
    "comparison": "catalytic_comparisons",
    "site_effect": "site_effects",
}
CATEGORIES = tuple(CATEGORY_SECTIONS)


def _sections(card, pin, readings):
    from .effect_properties import read_effect

    yield "activity_regulation", _activity_regulation(card, pin, cite=True)
    if card.get("annotations.regulatory_relations") is not None or any(
        r.get("source") == "SIGNOR" for r in card.quality.get("enrichments", ())
    ):
        yield (
            "activity_regulators",
            _regulatory_relations(card, pin, cite=True, activity_only=True),
        )
    for key in (
        "ligand_effects",
        "mutation_effects",
        "kinetic_participants",
        "catalytic_comparisons",
        "site_effects",
    ):
        yield key, read_effect(card, pin, key, cite=True, readings=readings)


def _select(key, item):
    """Keep the parent observation intact and make the basis of inclusion explicit."""
    if key == "activity_regulation":
        return "regulation", "regulatory_statement"
    if key == "activity_regulators":
        return "activity_regulator", "protein_activity"
    if key == "ligand_effects":
        return item["role"], item["effect_scope"]
    if key == "mutation_effects":
        if "activity" in item["description_topics"]["part_indices"]:
            return "mutation", "activity_mention"
    elif key == "kinetic_participants":
        return "kinetics", "experiment"
    elif key == "catalytic_comparisons":
        return "comparison", "whole_construct" if item[
            "status"
        ] == "curated" else "unresolved"
    elif key == "site_effects" and (item["effects"] or "claim" in item):
        return "site_effect", "deposited_instance" if item["effects"] else "unresolved"
    return None


def _state(sections, rows):
    states = {part["status"] for part in sections.values()}
    if "conflicting" in states:
        return "conflicting"
    if "partial" in states or (rows and "unavailable" in states):
        return "partial"
    if "unavailable" in states:
        return "unavailable"
    if rows:
        return "known"
    if states & {"known", "not_stated"}:
        return "not_stated"
    return "not_queried" if "not_queried" in states else "unknown_coverage"


def read(card, pin, readings, *, cite):
    """Combine local property answers, remapping each citation to selected rows only."""
    rows, sections, coverage, sources = [], {}, [], {}
    for key, answer in _sections(card, pin, readings):
        # Site-effect coverage can extend the deposit inventory of ligand_effects.
        for entry in answer.coverage:
            if "deposits" in entry:
                base = {k: v for k, v in entry.items() if k != "deposits"}
                if base in coverage:
                    coverage.remove(base)
            if entry not in coverage:
                coverage.append(entry)
        indices = {}
        for index, item in enumerate(answer.value or ()):
            selection = _select(key, item)
            if selection is None:
                continue
            category, scope = selection
            if key == "kinetic_participants" and item["record_status"] != "verified":
                # Keep the gap visible without offering unsupported measurements.
                item = {
                    k: item[k]
                    for k in ("entry_id", "record_status", "source_assertion_ids")
                }
                scope = "unresolved"
            indices[index] = len(rows)
            citations = {
                c.assertion_id: c.name
                for c in answer.sources
                if index in c.item_indices
            }
            ids = item.get("source_assertion_ids") or list(citations)
            # Multiple passages at one site can concern distinct experiments.
            # Keep their sources separate when projecting individual passages.
            for effect in item.get("effects", ()):
                if "source_assertion_ids" in effect:
                    effect["source_names"] = list(
                        dict.fromkeys(
                            name
                            for ref, name in citations.items()
                            if ref in effect["source_assertion_ids"]
                        )
                    )
            rows.append(
                {
                    "binding_sites": [],
                    **item,
                    "category": category,
                    "effect_scope": scope,
                    "source_property": key,
                    "source_index": index,
                    "source_assertion_ids": ids,
                    "source_names": list(
                        dict.fromkeys(
                            name for ref, name in citations.items() if ref in ids
                        )
                    ),
                }
            )
        sections[key] = {
            "status": answer.status,
            "reason": answer.reason,
            "rule": answer.selection_rule,
            "input_count": len(answer.value or ()),
            "selected_count": len(indices),
        }
        if cite:
            for citation in answer.sources:
                matched = [indices[i] for i in citation.item_indices if i in indices]
                if matched:
                    ref = (citation.capture_ref, citation.assertion_id)
                    _, targets = sources.setdefault(ref, (citation, []))
                    targets.extend(matched)
    status = _state(sections, rows)
    binding = {"activity_sections": sections}
    if readings.deck is not None:
        binding["ligand_deck_snapshot"] = readings.deck.snapshot_id()
    return PropertyAnswer(
        rows if rows or status == "not_stated" else None,
        [
            replace(c, item_indices=tuple(dict.fromkeys(targets)))
            for c, targets in sources.values()
        ],
        status=status,
        coverage=coverage,
        binding=binding,
        selection_rule=WITH_SIGNOR if "activity_regulators" in sections else RULE,
    )
