"""Acquire a scoped supplement to a retained protein ligand Deck."""

from copy import deepcopy

from smonitor import signal

from sabueso._private.argdigest import arg_digest
from sabueso._private.argdigest.argument.plan import digest_plan

from .deck import Deck
from .errors import ArgumentError, StorageError
from .source_acquisition import capture_acquisitions

RULE = "ligand_deck_enrichment@1"


def acquisitions(deck):
    """Read the initial ligand selection and each explicit supplement in order."""
    yield from acquisition_history(deck.meta)


def acquisition_history(meta):
    """Allow planning from stored intake metadata without reconstructing any Cards."""
    yield meta
    for step in meta.get("operations") or ():
        if not isinstance(step, dict) or step.get("operation") != "enrich_ligand_deck":
            continue
        params = step.get("parameters")
        if not isinstance(params, dict) or params.get("rule") != RULE:
            raise StorageError("Unrecognized ligand Deck supplement.")
        yield params


def _preview(protein, deck, plan, endpoint, ligand_refs, pubchem):
    from sabueso.tools.card.small_molecule import IDENTITY_RULE

    if (
        deck is None
        or deck.meta.get("kind") != "protein_ligands"
        or deck.meta.get("protein") != protein.id
        or deck.meta.get("identity_rule") != IDENTITY_RULE
    ):
        raise ArgumentError("Supply a ligand Deck built for this protein.")
    pin = protein.pinned_ref()
    for intake in acquisitions(deck):
        selection = intake.get("selection")
        if selection is not None and (
            not isinstance(selection, dict) or selection.get("protein_ref") != pin
        ):
            raise ArgumentError(
                "The ligand selection belongs to another protein revision."
            )
    if len(set(deck.ids())) != len(deck.cards):
        raise ArgumentError("The ligand Deck has multiple Cards for the same anchor.")

    sabio = any(ref.startswith("sabio_rk.compound:") for ref in ligand_refs or ())
    if pubchem and not sabio:
        raise ArgumentError(
            "PubChem verification requires explicit SABIO-RK participants."
        )
    if plan is not None:
        digest_plan(plan)
        if endpoint is not None or ligand_refs is not None:
            raise ArgumentError("A reviewed plan already specifies its filters.")
        endpoint, ligand_refs = plan["endpoint"], plan["ligand_refs"]
    elif endpoint is None and ligand_refs is None:
        raise ArgumentError(
            "Specify an endpoint, tested ligand_refs or a reviewed plan."
        )
    elif sabio or any(ref.startswith("brenda.compound:") for ref in ligand_refs or ()):
        # Enzyme records need not have a measurement. Keep these supplements
        # outside the tested-form planner.
        from .functional_effects import (
            verified_brenda_compounds,
            verified_sabio_compounds,
        )
        from .ligand_observations import _identity_index

        allowed = (
            verified_sabio_compounds(protein)
            if sabio
            else verified_brenda_compounds(protein)
        )
        provider = "SABIO-RK" if sabio else "BRENDA"
        if endpoint is not None or not set(ligand_refs) <= allowed:
            raise ArgumentError(
                f"Request verified {provider} compounds separately from tested forms and endpoints.",
                argument="ligand_refs",
            )
        links, anchors = _identity_index(protein, deck)
        if any(len(anchors[ref]) > 1 for ref in ligand_refs):
            raise ArgumentError(
                f"Review conflicting {provider} identities before enrichment."
            )
        missing = [ref for ref in ligand_refs if not links.get(ref)]
        return {
            "protein_ref": pin,
            "ligand_deck_snapshot": deck.snapshot_id(),
            "endpoint": None,
            "ligand_refs": ligand_refs,
            "acquire": {"ligand_refs": missing, "structure_ligands": None}
            if missing
            else None,
        }

    current = protein.plan_ligand_deck(
        ligand_deck=deck, endpoint=endpoint, ligand_refs=ligand_refs
    )
    # Only the local reading can authorize a request. A column may have
    # different display indices for the same chemical comparison.
    if plan is not None and any(
        key not in plan or plan[key] != value
        for key, value in current.items()
        if key not in {"member_indices", "protein_indices"}
    ):
        raise ArgumentError(
            "The plan does not match this protein and ligand Deck. Replan first."
        )
    return current


def _incorporate(result, supplement):
    from .molecule_enrichment import add_ligand_support

    indices = {card.id: i for i, card in enumerate(result.cards)}
    changes = []
    for piece in supplement.cards:
        index = indices.get(piece.id)
        before = None
        if index is None:
            index = len(result.cards)
            result.add(piece, basis=deepcopy(supplement.basis(piece.id)))
        else:
            member = result.cards[index]
            before = member.pinned_ref()
            add_ligand_support(member, piece)
        changes.append(
            {
                "member_index": index,
                "before": before,
                "acquired": piece.pinned_ref(),
                "after": result.cards[index].pinned_ref(),
            }
        )
    return changes


@capture_acquisitions
def _acquire(protein_card, result, preview, clients):
    from sabueso.tools.card.small_molecule import ligand_deck

    supplement = ligand_deck(protein_card, **preview["acquire"], **clients)
    params = {
        "rule": RULE,
        "protein_ref": preview["protein_ref"],
        "input_deck_snapshot": preview["ligand_deck_snapshot"],
        "supplement_snapshot": supplement.snapshot_id(),
        "endpoint": preview["endpoint"],
        "ligand_refs": preview["ligand_refs"],
        "selection": supplement.meta["selection"],
        "structure_ligands": supplement.meta["structure_ligands"],
        "sources": supplement.meta["sources"],
        "unanchored": supplement.meta["unanchored"],
        "changes": _incorporate(result, supplement),
    }
    if "reading_scope" in preview:
        params["reading_scope"] = deepcopy(preview["reading_scope"])
    result.meta.setdefault("operations", []).append(
        {"operation": "enrich_ligand_deck", "parameters": params}
    )
    return result


@signal(tags=["api", "small_molecule", "deck"])
@arg_digest()
def enrich_ligand_deck(
    protein_card,
    ligand_deck,
    *,
    plan=None,
    endpoint=None,
    ligand_refs=None,
    chembl_client=None,
    ccd_client=None,
    unichem_client=None,
    brenda_client=None,
    sabio_rk_client=None,
    pubchem=False,
    pubchem_client=None,
    skip_digestion=False,
) -> Deck:
    """Return an independent ligand Deck with missing site comparison records.

    Choose an endpoint, exact tested records, or both. Alternatively pass
    one reviewed plan for these exact inputs, including for a broad request.
    Supplement BRENDA roles or SABIO-RK participants in a separate call per
    provider, with explicit compound references and no endpoint or plan.
    Set pubchem=True to check a single cited CID for a missing SABIO-RK key.
    Source clients receive only the missing selection. An empty selection
    retains the snapshot without acquisition. Replan to see remaining gaps.

    Original intake metadata stays on the Deck. Each supplement appears
    in ``meta["operations"]``. Save runtime ``acquisition_traces`` separately.
    """
    preview = _preview(protein_card, ligand_deck, plan, endpoint, ligand_refs, pubchem)
    result = Deck(
        [card._detached_copy() for card in ligand_deck.cards],
        meta=deepcopy(ligand_deck.meta),
    )
    result._prior_acquisition_traces = ligand_deck.acquisition_traces
    if preview["acquire"] is None:
        return result
    # Any existing anchor may receive new support. Reject a damaged
    # original before consulting the first provider.
    from .molecule_enrichment import _context

    for member in result.cards:
        _context(member)
    clients = dict(
        chembl_client=chembl_client,
        ccd_client=ccd_client,
        unichem_client=unichem_client,
        brenda_client=brenda_client,
        sabio_rk_client=sabio_rk_client,
        pubchem=pubchem,
        pubchem_client=pubchem_client,
    )
    return _acquire(protein_card, result, preview, clients)
