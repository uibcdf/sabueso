"""Source statements and measured endpoints from a protein enzyme_activity reading."""

from copy import deepcopy

from sabueso._private.argdigest import arg_digest

from .errors import ArgumentError
from .mutation_table import topic_columns
from .protein_table import ProteinTable, project_table, unchecked_section
from .tables import (
    _identity_assertions,
    _join,
    _protein_context,
    _protein_groups,
    _uncertainty_columns,
    _unique,
)

RULE = "protein_enzyme_activity_table@2"


def _observations(items):
    """Count a constant assigned to a declared role only on that participant."""
    assigned = {
        (item["role_assertion_id"], m["index"])
        for item in items
        if item["effect_scope"] == "reaction_participant"
        for m in item["measurements"]
    }
    for index, item in enumerate(items):
        if item["category"] == "kinetics":
            constants = [
                p for p in item.get("parameters", ()) if p["role"] == "Constant"
            ]
            for p in constants:
                if (item["source_assertion_ids"][0], p["index"]) not in assigned:
                    yield index, p, {}
            if not constants:
                yield index, {}, {}
        elif item.get("effects"):
            for effect in item["effects"]:
                yield index, {}, effect
        else:
            for m in item.get("measurements") or [{}]:
                yield index, m, {}


def _comparison_columns(reference, variant):
    """Compute a ratio only for the two positive-scope point readings of a curated pair."""
    from math import isfinite

    import pyunitwizard as puw

    from .quantities import quantity_node, to_quantity

    result = dict(
        variant_reference_ratio=None,
        ratio_status="not_applicable",
        ratio_rule="catalytic_construct_ratio@1",
    )
    if not reference or not variant:
        return result
    a, b = (record["parameter"] for record in (reference, variant))
    if any(
        p.get("end") is not None or p.get("relation") not in (None, "=") for p in (a, b)
    ):
        return dict(result, ratio_status="not_point_values")
    unit = str(puw.get_unit(a["start"]))
    x, y = (float(puw.get_value(p["start"], to_unit=unit)) for p in (a, b))
    if x <= 0 or y < 0 or not all(map(isfinite, (x, y, y / x))):
        # A zero reference would make the ratio undefined.
        return dict(result, ratio_status="invalid_values")
    return dict(
        result,
        variant_reference_ratio=to_quantity(quantity_node(y / x, "dimensionless")),
        ratio_status="computed",
    )


def _experiment(item, measurement):
    # A curated comparison has two recorded constructs and one checked context.
    reference, variant = item.get("reference"), item.get("variant")
    if item["category"] != "comparison" or item["effect_scope"] == "unresolved":
        reference, variant = {}, {}
    experiment = variant or item
    return {
        "ec_number": experiment.get("ec_number"),
        "entry_id": experiment.get("entry_id"),
        "reference_entry_id": reference.get("entry_id"),
        **_comparison_columns(reference, variant),
        "reference_value": reference.get("parameter", {}).get("start"),
        "variant_value": variant.get("parameter", {}).get("start"),
        **_conditions(experiment, item.get("assay")),
        "activity_id": item.get("activity_id"),
        **_readout(item, measurement, variant.get("parameter", {}).get("type")),
    }


def _conditions(experiment, assay):
    """Keep construct and reaction context beside each measured value."""
    conditions = experiment.get("conditions") or {}
    construct = experiment.get("construct") or {}
    reaction = experiment.get("reaction") or {}
    return {
        "construct": construct.get("variant"),
        "composition": construct.get("composition"),
        "construct_description": construct.get("description"),
        "reaction": reaction.get("equation"),
        "substrates": _unique(
            p["name"]
            for p in reaction.get("participants", ())
            if p["role"] == "Substrate"
        ),
        "temperature": conditions.get("temperature", {}).get("start"),
        "temperature_end": conditions.get("temperature", {}).get("end"),
        "ph": conditions.get("ph", {}).get("start"),
        "ph_end": conditions.get("ph", {}).get("end"),
        "buffer": conditions.get("buffer"),
        "conditions_comment": conditions.get("comment"),
        "assay": assay,
        "assay_description": conditions.get("description"),
        "assay_variant": conditions.get("variant_mutation"),
    }


def _readout(item, measurement, fallback_endpoint=None):
    """Flatten a quantity or interval and retain the native parameter index."""
    return {
        "parameter_index": measurement.get("index"),
        "participant_index": measurement.get(
            "participant_index", item.get("participant_index")
        ),
        "participant_status": measurement.get("participant_status"),
        "species_key": measurement.get("species_key"),
        "endpoint": measurement.get("type") or fallback_endpoint,
        "relation": measurement.get("relation"),
        "value": measurement.get("value", measurement.get("start")),
        "upper_value": measurement.get("upper_value", measurement.get("end")),
        "standard_deviation": measurement.get("standard_deviation"),
        "reported_unit": measurement.get("reported_unit"),
        "result_status": measurement.get("status") or item.get("measurement_status"),
        **_uncertainty_columns(measurement.get("uncertainty")),
    }


def _statement(item, effect):
    annotation = item.get("annotation", {})
    substitution = annotation.get("substitution") or {}
    claim = effect.get("claim") or item.get("claim") or {}
    # The detailed site groups every passage for a single deposited instance.
    # A flat row cites only its own passage and the shared site support.
    other_claims = {
        other["claim"]["source_assertion_id"]
        for other in item.get("effects", ())
        if other["claim"]["source_assertion_id"] != claim.get("source_assertion_id")
    }
    linked = effect.get("measurement") or {}
    change = effect.get("mutation") or {}
    doc = item.get("document") or {}
    evidence = [e for s in item.get("support", ()) for e in s["eco"]]
    regulation = item if item["category"] == "activity_regulator" else {}
    regulator = regulation.get("regulator", {})
    target = regulation.get("target", {})
    pointer = regulation.get("publication_pointer", "")
    return {
        "category": item["category"],
        "effect_scope": item["effect_scope"],
        "source": _join(effect.get("source_names", item["source_names"])),
        "source_assertion_ids": _unique(
            k
            for k in effect.get("source_assertion_ids", item["source_assertion_ids"])
            if k not in other_claims
        ),
        "relationship_id": item.get("relationship_id"),
        "role": item.get("role"),
        "molecule_ref": item.get("molecule_ref"),
        "compound_id": item.get("compound_id"),
        "name": item.get("name"),
        "enzyme_id": item.get("enzyme_id"),
        "role_id": item.get("role_id"),
        "relation_id": regulation.get("relation_id"),
        "regulator": regulator.get("name"),
        "regulator_type": regulator.get("type"),
        "regulator_database": regulator.get("database"),
        "regulator_id": regulator.get("id"),
        "regulator_complex": regulator.get("complex_id"),
        "regulator_modification": regulator.get("modification"),
        "target_complex": target.get("complex_id"),
        "target_modification": target.get("modification"),
        "cell": regulation.get("cell"),
        "tissue": regulation.get("tissue"),
        "effect": regulation.get("effect"),
        "mechanism": regulation.get("mechanism"),
        "direct": regulation.get("direct"),
        "reported_taxon": regulation.get("taxon_id"),
        "reported_residue": regulation.get("residue"),
        "publication_pointer": regulation.get("publication_pointer"),
        "description": claim.get("text")
        or annotation.get("description")
        or item.get("text"),
        **topic_columns(item),
        "molecule": item.get("molecule"),
        "original": substitution.get("original"),
        "positions": _join(item.get("positions")) or None,
        "alternatives": _join(substitution.get("alternatives")),
        "site_effect": effect.get("effect"),
        "deposit_publication": item.get("publication_ref"),
        "measurement_ref": linked.get("relationship_id"),
        "measurement_source": linked.get("source"),
        "tested_form": linked.get("molecule_ref"),
        "linked_assay": linked.get("assay"),
        "linked_endpoint": linked.get("type"),
        "linked_relation": linked.get("relation"),
        "linked_value": linked.get("normalized"),
        "linked_upper_value": linked.get("normalized_upper"),
        "linked_result_status": linked.get("result_status"),
        "identity_assertion_ids": _identity_assertions([effect.get("identity")]),
        "mutation_ref": _join(change.get("source_assertion_ids")) or None,
        "mutation_positions": _join(change.get("positions")) or None,
        "site_ligand_ref": item.get("ligand_ref")
        if item["category"] == "site_effect"
        else None,
        "structure_ref": item.get("structure_ref"),
        "asym_id": item.get("asym_id"),
        "claim_id": claim.get("source_assertion_id"),
        "publication": claim.get("publication"),
        "locator": claim.get("locator"),
        "pubmed": _unique(
            [
                doc.get("pubmed"),
                item.get("pubmed_id"),
                pointer if pointer.isascii() and pointer.isdecimal() else None,
                *(
                    e.get("id")
                    for e in [*evidence, *item.get("eco", [])]
                    if e.get("source") == "PubMed"
                ),
            ]
        ),
        "shared_pubmed": _unique(
            r.get("pubmed_id") for r in item.get("shared_references", ())
        ),
        "doi": doc.get("doi"),
        "status": item.get("status")
        or item.get("record_status")
        or item.get("effect_status"),
        "reason": item.get("reason"),
    }


def _project(answer):
    return [
        {
            "activity_index": index,
            **_statement(answer.value[index], effect),
            **_experiment(answer.value[index], measurement),
        }
        for index, measurement, effect in _observations(answer.value)
    ]


def _rows(answers, category):
    for group in _protein_groups(answers):
        original = group[0]
        rows = _project(original)
        if any(
            (a.status, a.reason) != (original.status, original.reason)
            or _project(a) != rows
            for a in group[1:]
        ):
            raise ArgumentError(
                argument="activity_reading",
                reason="copies disagree on the source observations",
            )
        context = _protein_context(group)
        for row in rows:
            if category is None or row["category"] == category:
                # Conversion of a projected quantity must leave the reading intact.
                yield {**deepcopy(row), **context, "rule": RULE}


def _explain_empty(answers, filters):
    # An unrequested section can sit next to a supported observation,
    # or next to a checked section with no statements.
    from .enzyme_activity import CATEGORY_SECTIONS

    section = CATEGORY_SECTIONS.get(filters.get("category"))
    if not section:
        return {}
    states = set()
    for answer in answers:
        parts = (answer.binding or {}).get("activity_sections", {})
        if section not in parts:
            return {}
        states.add(parts[section]["status"])
    result = {"section_statuses": {section: sorted(states)}}
    if len(states) == 1 and "known" not in states:
        status = next(iter(states))
        result.update(
            reason=status, summary=f"The captured {section} status is {status}."
        )
        if section == "kinetic_participants" and status == "not_queried":
            result.update(unchecked_section(answers, "annotations.enzyme_kinetics"))
    elif len(states) > 1:
        result.update(
            reason="mixed_coverage",
            summary=f"Coverage differs across inputs for {section}.",
        )
    return result


@arg_digest()
def enzyme_activity_table(
    activity_reading, *, category=None, skip_digestion=False
) -> ProteinTable:
    """Project one detailed enzyme_activity answer or column into flat rows.

    Select regulation, activity_regulator, inhibitor, activator, mutation, kinetics, comparison or
    site_effect. Each kinetic constant appears once, under its explicit role
    when assigned, otherwise under kinetics. Variables remain experimental
    conditions. Use activity_index to recover the complete source context.
    """
    return project_table(
        "enzyme_activity",
        activity_reading,
        _rows,
        explain_empty=_explain_empty,
        category=category,
    )


def protein_table(proteins, category, options):
    from sabueso._private.argdigest.argument.category import digest_category

    for key in ("output", "return_indices"):
        if key in options:
            raise ArgumentError(
                argument=key, reason="an enzyme activity table returns flat rows"
            )
    category = digest_category(category)
    reading = proteins.enzyme_activity(output="both", **options)
    return enzyme_activity_table(reading, category=category)
