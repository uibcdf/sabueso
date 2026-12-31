"""Flat observations from ligand profiles, preserving their distinct scopes."""

from itertools import zip_longest

from sabueso._private.argdigest import arg_digest

from .enzyme_activity_table import _conditions, _readout
from .errors import ArgumentError
from .ligand_assay import columns as assay_columns
from .ligand_assay import result_status
from .ligand_profiles import ASSAYS, CLAIMS, DEPOSITS, KINETICS, ROLES, SITES
from .ligand_report import ENDPOINT_GROUPS
from .ligand_table import _project_ligands, _site_availability, _site_columns
from .protein_table import LigandTable, unchecked_section
from .tables import (
    _identity_assertions,
    _join,
    _protein_context,
    _protein_groups,
    _unique,
)

RULE = "protein_ligand_profile_table@1"
CATEGORIES = ("assay", "deposit", "kinetics", "role", "site_only")


def _profile(profile):
    sites = profile[SITES]
    status = profile["status"]
    identity = profile["identity"]
    return {
        "ligand_ref": profile["ligand_ref"],
        "records": _join(profile["records"]),
        "names": _join(profile["names"]),
        "identity_status": identity["status"],
        "anchors": _join(identity["anchors"]),
        "identity_assertion_ids": _identity_assertions([identity]),
        "link_scope": profile["link_scope"],
        "site_status": status[SITES],
        "site": _site_availability(sites, status[SITES]),
        "site_count": len(sites),
        **_site_columns(sites),
        "site_residues": _unique(r for s in sites for r in s["residue_labels"] or ()),
        "site_effect_status": status[CLAIMS],
        "site_effect_assertion_ids": _unique(
            effect["claim"]["source_assertion_id"]
            for site in profile[CLAIMS]
            for effect in site["effects"]
        ),
        "assay_status": status[ASSAYS],
        "affinity_status": status["binding_affinities"],
        "deposit_status": status[DEPOSITS],
        "role_status": status[ROLES],
        "kinetics_status": status.get(KINETICS, "not_queried"),
    }


def _assay(m):
    # Keep the tested form and the source's qualifiers even for a missing readout.
    return {
        "type": m["type"],
        "relation": m["relation"],
        "value": m["normalized"],
        "upper_value": m["normalized_upper"],
        "status": result_status(m),
        "reported_unit": m["units"],
        "uncertainty": m.get("uncertainty"),
    }


def _observations(profile):
    # ChEMBL actions belong to the original assay. SABIO-RK roles belong to
    # the original participant. Neither introduces a second measurement.
    actions = {
        e["relationship_id"]: e for e in profile[ROLES] if e["source"] == "ChEMBL"
    }
    for item in profile[ASSAYS]:
        yield "assay", item, _assay(item), actions.get(item["relationship_id"], {})
    for item in profile[DEPOSITS]:
        yield (
            "deposit",
            item,
            {
                "type": item["endpoint"],
                "relation": item["relation"],
                "value": item["quantity"],
                "status": "quantified",
            },
            {},
        )
    for participant in profile.get(KINETICS, ()):
        for constant in participant["measurements"] or [{}]:
            yield "kinetics", participant, constant, participant
    for item in profile[ROLES]:
        if item["source"] == "BRENDA":
            yield "role", item, {}, item


def _observation(category, item, measurement, effect):
    document = item.get("document_record") or {}
    experiment = (
        item if category == "kinetics" else {"conditions": item.get("assay_record")}
    )
    return {
        "category": category,
        "source": "RCSB PDB" if category == "deposit" else item["source"],
        "source_assertion_ids": _join(item["source_assertion_ids"]),
        "molecule_ref": item.get("molecule_ref", item.get("ligand_ref")),
        "parent_ref": item.get("parent_ref"),
        **assay_columns(item),
        "role": effect.get("role"),
        "effect_scope": effect.get("effect_scope"),
        "role_assertion_id": effect.get("role_assertion_id"),
        "compound_id": item.get("compound_id"),
        "enzyme_id": item.get("enzyme_id"),
        "role_id": item.get("role_id"),
        "ec_number": item.get("ec_number"),
        "entry_id": item.get("entry_id"),
        "construct_expressions": _join(
            (item.get("construct") or {}).get("expressions")
        ),
        **_conditions(experiment, item.get("assay")),
        **_readout(item, measurement),
        "activity_id": item.get("activity_id"),
        "relationship_id": item.get("relationship_id"),
        "target_ref": (item.get("target_scope") or {}).get("subject_ref"),
        "group": item.get("group"),
        "copy": item.get("copy"),
        "test_concentration": item.get("test_concentration"),
        "stated_value": (item.get("reported_measurement") or {}).get("stated_value"),
        "endpoint_kind": item.get("endpoint_kind"),
        "reported_action": (item.get("reported_action") or {}).get("action_type"),
        "document": item.get("document"),
        "pubmed": document.get("pubmed") or item.get("pubmed_id"),
        "shared_pubmed": _unique(
            r.get("pubmed_id") for r in item.get("shared_references", ())
        ),
        "doi": document.get("doi"),
        "structure_ref": item.get("structure_ref"),
        "source_index": item.get("source_index"),
        "provider": item.get("provider"),
        "link": item.get("link"),
        "measurement_scope": item.get("measurement_scope"),
        "contact_status": item.get("contact_status"),
        "reference_sequence_identity": item.get("reference_sequence_identity"),
    }


def _project(answer, ligand_ref=None):
    for index, profile in enumerate(answer.value):
        if not _member(profile, ligand_ref):
            continue
        context = {"profile_index": index, **_profile(profile)}
        emitted = False
        for observation in _observations(profile):
            emitted = True
            yield {**context, **_observation(*observation)}
        if not emitted:
            # A site inventory survives even when no assay, role or kinetic
            # participant was supplied. Never create a row per site per assay.
            item = {
                "source": context["site_sources"],
                "source_assertion_ids": context["site_assertion_ids"],
            }
            yield {**context, **_observation("site_only", item, {}, {})}


def _matches(row, endpoint):
    if endpoint is None:
        return True
    if endpoint in ENDPOINT_GROUPS:
        return (
            row["category"] == "assay" and row["endpoint"] in ENDPOINT_GROUPS[endpoint]
        )
    if endpoint == "other":
        return row["category"] == "assay" and row["endpoint_kind"] == "other"
    return row["endpoint"] == endpoint


def _member(profile, ligand_ref):
    return (
        ligand_ref is None
        or ligand_ref == profile["ligand_ref"]
        or ligand_ref in profile["records"]
    )


def _spelling(label):
    # Only offer punctuation and case hints. Never match a chemical identity
    # or substitute one measurement label for another in the actual filter.
    return label.casefold().translate(str.maketrans("", "", "-_ "))


def _section(filters):
    category = filters.get("category")
    if filters.get("endpoint") == "affinity" and category in (None, "assay"):
        return "binding_affinities"
    if category is None:
        if "construct" in filters or "composition" in filters:
            return KINETICS
        if (
            filters.get("endpoint") in ENDPOINT_GROUPS
            or filters.get("endpoint") == "other"
        ):
            return ASSAYS
    return {"kinetics": KINETICS, "assay": ASSAYS, "deposit": DEPOSITS}.get(category)


def _filter_conflict(filters):
    category, endpoint = filters.get("category"), filters.get("endpoint")
    kinetic = "construct" in filters or "composition" in filters
    if kinetic and category not in (None, "kinetics"):
        return "Construct and composition filters apply only to kinetic observations."
    if (endpoint in ENDPOINT_GROUPS or endpoint == "other") and (
        kinetic or category not in (None, "assay")
    ):
        return "Endpoint groups apply only to direct assays. Use an exact endpoint for other measurements."
    if endpoint and category in {"site_only", "role"}:
        return "Site-only records and standalone roles have no measurement endpoint."
    return None


def _explain_empty(answers, filters):
    result = _profile_scope(answers, filters)
    if conflict := _filter_conflict(filters):
        result.update(
            reason="no_match", summary=conflict, suggestions={}, filter_conflict=True
        )
    return result


def _profile_scope(answers, filters):
    """Use the requested ligand's own section states and observed labels."""
    section = _section(filters)
    area = {
        KINETICS: "annotations.enzyme_kinetics",
        ASSAYS: "relationships.has_bioactivity",
        "binding_affinities": "relationships.has_bioactivity",
    }.get(section)
    if not any(a.value for a in answers):
        return unchecked_section(answers, area) if area else {}
    if any(
        not a.value and a.status not in {"not_applicable", "not_stated"}
        for a in answers
    ):
        return dict(
            reason="mixed_coverage",
            summary="Some inputs could not be checked. Inspect the individual input states.",
        )
    profiles = [
        p
        for group in _protein_groups(answers)
        for p in group[0].value
        if _member(p, filters.get("ligand_ref"))
    ]
    if not profiles:
        return dict(
            reason="ligand_not_in_reading",
            summary="No captured profile contains that exact reference. Check the ligand Deck and source records.",
        )
    fields = {k for p in profiles for k in p["status"]} | {KINETICS}
    states = {
        k: sorted({p["status"].get(k, "not_queried") for p in profiles})
        for k in sorted(fields)
    }
    labels = {"endpoint": set(), "construct": set()}
    for profile in profiles:
        for category, item, measurement, _ in _observations(profile):
            if filters.get("category", category) != category:
                continue
            if measurement.get("type"):
                labels["endpoint"].add(measurement["type"])
            if variant := (item.get("construct") or {}).get("variant"):
                labels["construct"].add(variant)
    result = dict(
        section_statuses=states, available={k: sorted(v) for k, v in labels.items()}
    )
    for key, choices in labels.items():
        label = filters.get(key)
        if (
            not label
            or label in choices
            or (key == "endpoint" and label in ENDPOINT_GROUPS)
        ):
            continue
        hints = [v for v in choices if _spelling(label) == _spelling(v)]
        if len(hints) == 1:
            return dict(
                result,
                reason="label_mismatch",
                suggestions={key: hints[0]},
                summary=f"No exact {key} match. The captured label is {hints[0]!r}.",
            )

    if filters.get("site") == "linked" and (
        not section or states[section] == ["reported"]
    ):
        section = SITES
    if section and len(states[section]) > 1:
        return dict(
            result,
            reason="mixed_coverage",
            summary=f"The selected profiles have different {section} states.",
        )
    if section and len(states[section]) == 1:
        status = states[section][0]
        if status != "reported":
            if area and section != SITES and status == "not_queried":
                if message := unchecked_section(answers, area):
                    return {**result, **message}
            if section == "binding_affinities" and status == "not_stated":
                hint = (
                    "The retained direct assays state no Kd or Ki for this selection."
                )
            else:
                hint = f"The captured {section} status is {status}."
            return dict(result, reason=status, summary=hint)
    return result


def _rows(answers, ligand_ref, endpoint, **filters):
    for group in _protein_groups(answers):
        original = group[0]
        if any(
            (a.status, a.reason, a.selection_rule)
            != (original.status, original.reason, original.selection_rule)
            for a in group[1:]
        ):
            raise ArgumentError(
                argument="profile_reading",
                reason="copies disagree on the ligand profiles",
            )
        context = _protein_context(group)
        # Check even observations outside the requested filters. Placements
        # can vary by copy, the source observations and their order cannot.
        # A single input has no copy agreement to check. Avoid flattening
        # unrelated profiles, keeping the original unfiltered indices.
        selected = ligand_ref if len(group) == 1 else None
        for row, *copies in zip_longest(*(_project(a, selected) for a in group)):
            if any(copy != row for copy in copies):
                raise ArgumentError(
                    argument="profile_reading",
                    reason="copies disagree on the ligand profiles",
                )
            profile = original.value[row["profile_index"]]
            if not _member(profile, ligand_ref):
                continue
            if not _matches(row, endpoint) or any(
                v is not None and row[k] != v for k, v in filters.items()
            ):
                continue
            yield (
                row["site"],
                {
                    **row,
                    **context,
                    "profile_rule": original.selection_rule,
                    "rule": RULE,
                },
            )


@arg_digest()
def ligand_profile_table(
    profile_reading,
    *,
    ligand_ref=None,
    endpoint=None,
    construct=None,
    composition=None,
    site=None,
    category=None,
    skip_digestion=False,
) -> LigandTable:
    """Project a detailed ligand_profiles answer or column from one query.

    Match a profile by its exact reference or a member record. Select an exact
    endpoint across sources, or use affinity, inhibition_assays or other for
    direct assays. Construct labels and composition apply to kinetic entries.
    Site availability (linked, not_linked or unresolved) describes the ligand.
    Use profile_index to recover the separate sites and complete provenance.
    When the site filter excludes rows, rows.explain()["site_filter"] includes
    up to three examples and the other filters to repeat the comparison.
    Use rows.review_assays() to compare the direct assay descriptions.
    """
    return _project_ligands(
        "ligand_profiles",
        profile_reading,
        _rows,
        explain_empty=_explain_empty,
        ligand_ref=ligand_ref,
        endpoint=endpoint,
        construct=construct,
        composition=composition,
        site=site,
        category=category,
    )


def protein_table(
    proteins, options, *, ligand_ref, endpoint, construct, composition, site, category
):
    """Validate the selectors before resolving the protein query."""
    from sabueso._private.argdigest.argument.category import digest_category
    from sabueso._private.argdigest.argument.composition import digest_composition
    from sabueso._private.argdigest.argument.construct import digest_construct
    from sabueso._private.argdigest.argument.endpoint import digest_endpoint
    from sabueso._private.argdigest.argument.ligand_ref import digest_ligand_ref
    from sabueso._private.argdigest.argument.site import digest_site

    for key in ("output", "return_indices"):
        if key in options:
            raise ArgumentError(
                argument=key, reason="a ligand profile table returns flat rows"
            )
    caller = __name__ + ".ligand_profile_table"
    filters = dict(
        ligand_ref=digest_ligand_ref(ligand_ref, caller),
        endpoint=digest_endpoint(endpoint, caller),
        construct=digest_construct(construct, caller),
        composition=digest_composition(composition, caller),
        site=digest_site(site, caller),
        category=digest_category(category, caller),
    )
    reading = proteins.ligand_profiles(output="both", **options)
    return ligand_profile_table(reading, **filters)
