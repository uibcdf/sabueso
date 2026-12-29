"""Local follow-up options for captured questions. Never acquire records."""

from copy import deepcopy

from .tables import _scope

RULE = "protein_query_guidance@1"


def _options(name, filters):
    """Narrow the normal property scope to the actual question."""
    from .card_enrichment import CONCEPTS

    category = filters.get("category")
    if category == "kinetics" or "construct" in filters or "composition" in filters:
        return CONCEPTS["kinetic_participants"]
    if name == "enzyme_activity" and category:
        return CONCEPTS.get(
            {
                "inhibitor": "inhibitors",
                "activator": "activators",
                "activity_regulator": "activity_regulators",
            }.get(category),
            (),
        )
    if name in {"reported_sites", "site_mutations"}:
        if filters.get("site") == "active":
            return ()
        if filters.get("site") == "family":
            return ("family_sites",)
    if name == "ligand_profiles":
        from .ligand_report import ENDPOINT_GROUPS, ENDPOINT_KINDS

        if filters.get("endpoint") not in (
            None,
            "other",
            *ENDPOINT_GROUPS,
            *ENDPOINT_KINDS,
        ):
            return ()
        if category == "role":
            return CONCEPTS["enzyme_modulators"]
        if category == "deposit":
            return ()  # A PDB entry must be selected explicitly.
        if category == "site_only":
            return CONCEPTS["binding_sites"]
        if "endpoint" in filters or category == "assay":
            return CONCEPTS["ligand_site_links"]
    return CONCEPTS.get(name, ())


def _source_step(answer, filters):
    from .card_enrichment import SOURCES, _default_option

    # A gap, provider failure or controlled exclusion needs review. Only
    # suggest an initial plan for an unchecked source within this question.
    states = {}
    for row in answer.coverage:
        states.setdefault(row.get("source"), set()).add(row.get("state"))
    attempted = {gap["source"] for gap in answer.request_gaps}
    keys = [
        k
        for k in _options(answer.property_name, filters)
        if states.get(SOURCES[k]) == {"not_queried"} and SOURCES[k] not in attempted
    ]
    if not keys:
        return None
    sources = [SOURCES[k] for k in keys]
    return {
        "method": "plan_enrichment",
        "options": {k: _default_option(k) for k in keys},
        "sources": sources,
        "summary": f"Use card.plan_enrichment to check {', '.join(sources)}.",
    }


def _step(answer, filters, *, check_entries=False):
    if answer.status in {"not_applicable", "ambiguous", "unassigned", "conflicting"}:
        return None
    if answer.property_name in {"ligand_profiles", "ligand_site_links"}:
        from .ligand_plan import identity_step

        step = identity_step(answer, filters)
        if step:
            return step
        if check_entries:
            scope = (answer.binding or {}).get("pdb_entry_scope") or {}
            ids = [
                e["pdb_id"]
                for e in scope.get("entries", ())
                if e["component_status"] == "not_requested"
            ]
            if ids:
                noun = "entry" if len(ids) == 1 else "entries"
                return {
                    "rule": scope["rule"],
                    "method": "plan_enrichment",
                    "options": {"structures": ids},
                    "sources": ["RCSB PDB"],
                    "summary": f"Use card.plan_enrichment to preview {len(ids)} unchecked PDB {noun}.",
                }
    return _source_step(answer, filters)


def next_steps(answers, filters, reason):
    """Offer one local preview per captured subject and retain repeated input positions."""
    if len(answers) == 1 and answers[0]._guidance:
        return [deepcopy(answers[0]._guidance)]
    if reason in {"label_mismatch", "ligand_not_in_reading", "request_gap"}:
        return []
    groups = {}
    for index, answer in enumerate(answers):
        if not (answer.subject_ref or "").startswith("sabueso:protein:uniprot:"):
            continue
        groups.setdefault(_scope(answer), []).append(index)
    steps = []
    for indices in groups.values():
        answer = answers[indices[0]]
        check_entries = (
            reason == "not_linked"
            and filters.get("site") == "linked"
            and len(groups) == 1
            and len(indices) == len(answers)
        )
        if step := _step(answer, filters, check_entries=check_entries):
            steps.append(
                {
                    "rule": RULE,
                    "subject_ref": answer.subject_ref,
                    "ligand_deck_snapshot": (answer.binding or {}).get(
                        "ligand_deck_snapshot"
                    ),
                    "input_indices": indices,
                    **step,
                }
            )
    return steps
