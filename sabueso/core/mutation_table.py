"""Flat mutation readings, preserving complete source features across protein copies."""

from __future__ import annotations

from sabueso._private.argdigest import arg_digest

from .errors import ArgumentError
from .protein_table import ProteinTable, project_table
from .tables import (
    _identity_assertions,
    _join,
    _placements,
    _protein_context,
    _protein_groups,
    _unique,
)

RULE = "protein_mutation_table@1"


def topic_columns(change):
    """Project the exact passages selected by the reported topic rule."""
    parts = change.get("description_parts") or []
    source = change.get("description_topics") or {}
    topics = source.get("part_indices") or {}
    return {
        **{
            topic + "_text": "; ".join(parts[i] for i in topics.get(topic, ())) or None
            for topic in ("activity", "oligomerization", "stability")
        },
        "topic_rule": source.get("rule"),
    }


def _feature(change):
    annotation = change["annotation"]
    sequence = (annotation.get("location") or {}).get("sequence") or {}
    substitution = annotation.get("substitution") or {}
    support = change["support"]
    evidence = [ref for item in support for ref in item["eco"]]
    topics = change["description_topics"]["part_indices"]
    return {
        "kind": change["kind"],
        "feature_id": annotation.get("feature_id"),
        "reference": change["reference"],
        "sequence_versions": _join(change["sequence_versions"]),
        "source_start": sequence.get("start"),
        "start_modifier": sequence.get("start_modifier"),
        "source_end": sequence.get("end"),
        "end_modifier": sequence.get("end_modifier"),
        "positions": _join(change["positions"]) or None,
        "original": substitution.get("original"),
        "alternatives": _join(substitution.get("alternatives")),
        "description": annotation.get("description"),
        "effect_topics": _join(list(topics)),
        **topic_columns(change),
        "source": _unique(item["source"]["name"] for item in support),
        "source_records": _unique(item["source"].get("record_id") for item in support),
        "source_locators": _unique(item["locator"] for item in support),
        "cross_references": _unique(
            f"{ref['database']}:{ref['id']}"
            for ref in annotation.get("cross_references") or ()
            if ref.get("database") and ref.get("id")
        ),
        "eco_codes": _unique(ref.get("code") for ref in evidence),
        "pubmed": _unique(
            ref.get("id") for ref in evidence if ref.get("source") == "PubMed"
        ),
        "source_assertion_ids": _join(change["source_assertion_ids"]),
        "reference_assertion_ids": _join(change["reference_assertion_ids"]),
    }


def _sites(change):
    bindings = change["binding_sites"]
    functional = change["functional_sites"]
    sites = bindings + functional
    comparison = change["site_comparison"]
    return {
        "comparison_status": comparison["status"],
        "comparison_reason": comparison["reason"],
        "compared_site_count": comparison["compared_site_count"],
        "unplaced_site_count": comparison["unplaced_site_count"],
        "matched_site_count": len(sites),
        "binding_positions": _unique(p for s in bindings for p in s["matched"]),
        "active_positions": _unique(
            p for s in functional if s["kind"] == "active_site" for p in s["matched"]
        ),
        "family_positions": _unique(
            p for s in functional if s["kind"] == "family_site" for p in s["matched"]
        ),
        "ligand_refs": _unique(s["ligand_ref"] for s in bindings),
        "ligand_names": _unique((s["ligand"] or {}).get("name") for s in bindings),
        "identity_status": _unique(
            (s["identity"] or {}).get("status") for s in bindings
        ),
        "identity_assertion_ids": _identity_assertions(s["identity"] for s in bindings),
        "site_descriptions": _unique(s["description"] for s in functional),
        "site_sources": _unique(s["source"] for s in sites),
        "site_assertion_ids": _unique(
            [key for s in bindings for key in s["source_assertion_ids"]]
            + [s["source_assertion_id"] for s in functional]
        ),
    }


def _rows(answers, site, effect, position):
    for group in _protein_groups(answers):
        context = _protein_context(group)
        # Feature order belongs to this snapshot. Equal positions and substitutions
        # can occur in multiple independent source annotations.
        original = group[0].value
        if any(
            len(a.value) != len(original)
            or (a.status, a.reason) != (group[0].status, group[0].reason)
            for a in group[1:]
        ):
            raise ArgumentError(
                argument="mutation_reading",
                reason="copies disagree on reading status or the number of changes",
            )
        for index, change in enumerate(original):
            copies = [a.value[index] for a in group]
            feature, sites = _feature(change), _sites(change)
            if any(_feature(c) != feature or _sites(c) != sites for c in copies[1:]):
                raise ArgumentError(
                    argument="mutation_reading",
                    reason="copies disagree on a reported change or its sites",
                )
            if site and not sites[f"{site}_positions"]:
                continue
            if position is not None and position not in (change["positions"] or ()):
                continue
            if effect and effect not in change["description_topics"]["part_indices"]:
                continue
            yield {
                "change_index": index,
                **feature,
                **sites,
                **_placements(copies),
                **context,
                "rule": RULE,
            }


@arg_digest()
def mutation_table(
    mutation_reading, *, site=None, effect=None, position=None, skip_digestion=False
) -> ProteinTable:
    """Tabulate one site_mutations reading obtained with ``output="both"``.

    Select a one-based verified reference position or an overlap with a binding, active or family
    site. The effect filter selects mentions of activity, binding, expression,
    oligomerization or stability, including null and conditional statements.
    The full source feature remains the unit of interpretation. Use the
    detailed reading for coverage, per-site associations and placements.
    This projection makes no requests.
    """
    return project_table(
        "site_mutations",
        mutation_reading,
        _rows,
        site=site,
        effect=effect,
        position=position,
    )


def protein_table(proteins, site, effect, position, options):
    """Validate filters before constructing a query."""
    from sabueso._private.argdigest.argument.effect import digest_effect
    from sabueso._private.argdigest.argument.position import digest_position
    from sabueso._private.argdigest.argument.site import digest_site

    for key in ("output", "return_indices"):
        if key in options:
            raise ArgumentError(
                argument=key, reason="a mutation table returns flat rows"
            )
    caller = __name__ + ".mutation_table"
    site = digest_site(site, caller=caller)
    effect = digest_effect(effect, caller=caller)
    position = digest_position(position, caller=caller)
    reading = proteins.site_mutations(output="both", **options)
    return mutation_table(reading, site=site, effect=effect, position=position)
