"""A single reviewed selection for incremental ligand acquisition."""

from sabueso._private.argdigest._shared import refuse


def digest_plan(plan, caller=None):
    from sabueso.core.ligand_plan import RULE

    if caller == "sabueso.core.protein_reading.enrich_ligand_deck":
        from sabueso.core.reading_ligands import PLAN

        if (
            isinstance(plan, dict)
            and plan.get("rule") == PLAN
            and isinstance(plan.get("options"), dict)
        ):
            return plan
        raise refuse(
            "plan",
            type(plan).__name__,
            caller,
            "expected a reviewed plan from reading.plan_ligand_deck()",
        )

    if plan is None or (
        isinstance(plan, dict)
        and plan.get("rule") == RULE
        and {
            "protein_ref",
            "ligand_deck_snapshot",
            "endpoint",
            "ligand_refs",
            "acquire",
        }
        <= plan.keys()
    ):
        return plan
    raise refuse("plan", plan, caller, "expected one plan from plan_ligand_deck")
