"""Plan, acquire and compare exact ligand support across the roles of one reading."""

from collections import Counter, defaultdict
from copy import deepcopy

from sabueso._private.argdigest.argument.endpoint import digest_endpoint
from sabueso._private.argdigest.argument.ligand_refs import (
    digest_ligand_refs,
    is_ligand_ref,
)
from sabueso._private.argdigest.argument.ligand_scope import digest_ligand_scope
from sabueso._private.argdigest.argument.limit import digest_limit
from sabueso._private.argdigest.argument.retry import digest_retry
from sabueso._private.argdigest.argument.role import digest_role

from .deck import Deck
from .errors import ArgumentError, StorageError
from .ligand_enrichment import _acquire, acquisition_history
from .ligand_plan import _PROVIDERS
from .ligand_site_links import _requestable_site
from .ligand_table import _selected
from .snapshot import canonical_json

PLAN = "reading_ligand_plan@1"
KIND = "reading_ligands@1"
PROVIDERS = {**_PROVIDERS, "brenda.compound": "BRENDA", "sabio_rk.compound": "SABIO-RK"}


def _provider(ref):
    return PROVIDERS.get(ref.partition(":")[0])


def _attempts(meta):
    """Index unsuccessful lookups by exact record, including prior supplements."""
    attempts = {}
    for intake in acquisition_history(meta):
        selected = (intake.get("selection") or {}).get("records", [])
        rejected = {
            r["ref"]: r.get("reason")
            for r in intake.get("unanchored", [])
            if r.get("ref")
        }
        for outcome in intake.get("sources", []):
            source = outcome["source"]
            if source == "UniChem" and outcome.get("lookup") != "bindingdb_monomer":
                continue
            if source not in PROVIDERS.values():
                continue
            if source in ("BRENDA", "SABIO-RK"):
                ref = outcome.get("record")
                if ref and outcome["status"] != "added":
                    attempts[ref] = {
                        "status": outcome["status"],
                        "source": source,
                        "detail": rejected.get(ref)
                        or outcome.get("reason")
                        or outcome.get("detail"),
                    }
                continue
            errors = {
                e["record"]: e.get("detail")
                for e in outcome.get("errors", [])
                if isinstance(e, dict) and "record" in e
            }
            missing = set(outcome.get("missing", []))
            # Default ChEMBL/CCD batch outcomes can also name missing records.
            candidates = set(selected)
            if source in ("ChEMBL", "PDB CCD"):
                prefix = "chembl:" if source == "ChEMBL" else "pdb.ligand:"
                candidates.update(prefix + k for k in missing)
                candidates.update(k for k in rejected if k.startswith(prefix))
            for ref in candidates:
                if _provider(ref) != source:
                    continue
                if ref in errors or outcome["status"] == "error":
                    state, detail = "error", errors.get(ref) or outcome.get("detail")
                elif ref in rejected:
                    state, detail = "unanchored", rejected[ref]
                elif ref in missing or ref.partition(":")[2] in missing:
                    state, detail = "not_found", None
                else:
                    continue
                attempts[ref] = {"status": state, "source": source, "detail": detail}
    return attempts


_SCOPES = {
    "tested": ("measurements",),
    "sites": ("sites",),
    "tested_and_sites": ("measurements", "sites"),
    "enzyme": ("enzyme_roles", "kinetic_participants"),
    "all": ("measurements", "sites", "enzyme_roles", "kinetic_participants"),
}


def _indices(profile, scope, endpoint):
    """Group row indices once by original record, even within a newly merged profile."""
    fields = _SCOPES[scope]
    rows = defaultdict(lambda: {key: [] for key in _SCOPES["all"]})
    if "measurements" in fields:
        for i, assay in enumerate(profile["ligand_measurements"]):
            if _selected(assay, endpoint):
                rows[assay["molecule_ref"]]["measurements"].append(i)
    if "sites" in fields:
        for i, site in enumerate(profile["binding_sites"]):
            rows[site["site_ligand_ref"]]["sites"].append(i)
    if "enzyme_roles" in fields:
        for i, effect in enumerate(profile["ligand_effects"]):
            if effect["source"] in ("BRENDA", "SABIO-RK"):
                rows[effect["ligand_ref"]]["enzyme_roles"].append(i)
        for i, item in enumerate(profile.get("kinetic_participants", ())):
            rows[item["ligand_ref"]]["kinetic_participants"].append(i)
    return rows


def _observations(answer, scope, endpoint, refs):
    """Retain original profile and row indices, never substitute a parent or a name."""
    for index, profile in enumerate(answer["value"] or ()):
        identity = profile["identity"]
        indices = _indices(profile, scope, endpoint)
        for ref in profile["records"]:
            if ref not in indices or (refs is not None and ref not in refs):
                continue
            row = indices[ref]
            eligible = is_ligand_ref(ref) and (
                bool(row["enzyme_roles"] or row["kinetic_participants"])
                or (
                    bool(row["measurements"])
                    and ref.startswith(("chembl:", "bindingdb:"))
                )
                or (
                    ref.startswith("pdb.ligand:")
                    and any(
                        _requestable_site(profile["binding_sites"][i])
                        for i in row["sites"]
                    )
                )
            )
            yield (
                ref,
                {
                    **row,
                    "profile_index": index,
                    "eligible": eligible,
                    "status": identity["status"],
                    "anchors": list(identity["anchors"]),
                },
            )


def _coverage(observations, scope="all"):
    result = {}
    for key in _SCOPES[scope]:
        selected = [r for r in observations.values() if r[key]]
        anchored = [r for r in selected if r["status"] == "anchored"]
        result[key] = {
            "records": len(selected),
            "anchored_records": len(anchored),
            "observations": sum(len(r[key]) for r in selected),
            "anchored_observations": sum(len(r[key]) for r in anchored),
            "distinct_keys": len({a for r in anchored for a in r["anchors"]}),
        }
    return result


def _profiles(reading):
    from .protein_reading import LEGACY

    if reading._deck.meta["kind"] == LEGACY:
        raise StorageError(
            "Use reading.answers to inspect legacy JSON. A new plan needs a typed reading."
        )
    if "ligand_profiles" not in reading.list_properties():
        raise ArgumentError(
            "Capture ligand_profiles=True before planning ligand identities."
        )
    return {
        role: reading._deck.meta["answers"][role]["ligand_profiles"]
        for role in reading._roles
    }


def plan_for(reading, *, role, ligand_scope, endpoint, ligand_refs, limit, retry):
    answers = _profiles(reading)
    if role is not None and digest_role(role) not in answers:
        raise ArgumentError("The reading has no comparator.")
    scope = digest_ligand_scope(ligand_scope)
    endpoint = digest_endpoint(endpoint)
    refs = digest_ligand_refs(ligand_refs)
    limit = None if limit is None else digest_limit(limit)
    retry = digest_retry(retry)
    if scope in ("sites", "enzyme") and endpoint is not None:
        raise ArgumentError("Choose an assay scope to filter measurements by endpoint.")
    prior = reading._deck.meta["ligands"]
    attempts = _attempts(prior["meta"]) if prior is not None else {}
    coverage, records = {}, {}
    conflicts = set()
    selected_refs = set(refs) if refs else None
    for name, answer in answers.items():
        for profile in answer["value"] or ():
            if profile["identity"]["status"] == "conflicting":
                conflicts.update(profile["records"])
        if role and name != role:
            continue
        selected = dict(_observations(answer, scope, endpoint, selected_refs))
        coverage[name] = {
            "profile_status": answer["status"],
            "profile_reason": answer["reason"],
            "source_coverage": deepcopy(answer["coverage"]),
            **_coverage(selected, scope),
            "gaps": deepcopy((answer.get("binding") or {}).get("gaps", {})),
        }
        for ref, row in selected.items():
            records.setdefault(ref, {"roles": {}})["roles"][name] = row
    if refs and set(refs) - records.keys():
        raise ArgumentError(
            "Select exact records within the requested ligand scope.",
            argument="ligand_refs",
        )

    pending = []
    for ref, item in records.items():
        origins = item["roles"]
        keys = {k for r in origins.values() for k in r["anchors"]}
        attempt = attempts.get(ref)
        if ref in conflicts or len(keys) > 1:
            state = "conflicting"
        elif keys:
            state = "anchored"
        elif not any(r["eligible"] for r in origins.values()):
            state = "unsupported"
        elif attempt and not retry:
            state = attempt["status"]
        else:
            state = "pending"
            pending.append(ref)
        item.update(status=state, previous_attempt=attempt)
    # Prefer shared records. Stable ordering makes batches reproducible across saves.
    pending.sort(key=lambda ref: (-len(records[ref]["roles"]), ref))
    requested = pending[:limit]
    return {
        "rule": PLAN,
        "reading_snapshot": reading.snapshot_id(),
        "options": {
            "role": role,
            "ligand_scope": scope,
            "endpoint": endpoint,
            "ligand_refs": refs,
            "limit": limit,
            "retry": retry,
        },
        "coverage": coverage,
        "records": records,
        "counts": dict(Counter(r["status"] for r in records.values())),
        "records_by_source": dict(Counter(_provider(ref) for ref in requested)),
        "acquire": {"ligand_refs": requested} if requested else None,
        "deferred": pending[len(requested) :],
    }


def enrich(reading, plan, clients):
    from .molecule_enrichment import _context

    if (
        not isinstance(plan, dict)
        or plan.get("rule") != PLAN
        or not isinstance(plan.get("options"), dict)
    ):
        raise ArgumentError("Supply a plan from this reading.")
    try:
        reviewed = plan_for(reading, **plan["options"])
    except TypeError as exc:
        raise ArgumentError("Malformed ligand plan options.") from exc
    if canonical_json(reviewed) != canonical_json(plan):
        raise ArgumentError("The plan does not match this reading. Replan first.")

    deck = reading.ligand_deck
    if deck is None:
        deck = Deck([], {"kind": KIND})
    deck._prior_acquisition_traces = deepcopy(
        reading._deck.meta["acquisitions"]["ligand_deck"]
    )
    if reviewed["acquire"] is None:
        return deck
    if len(set(deck.ids())) != len(deck.cards):
        raise ArgumentError("The ligand Deck contains duplicate chemical anchors.")
    for molecule in deck.cards:
        _context(molecule)
    if deck.meta.get("kind") != KIND:
        deck.meta["initial_kind"] = deck.meta.get("kind")
        deck.meta["kind"] = KIND
        if "protein" in deck.meta:
            deck.meta["initial_protein"] = deck.meta.pop("protein")

    batches = {}
    for ref in reviewed["acquire"]["ligand_refs"]:
        origins = reviewed["records"][ref]["roles"]
        owner = next(
            r for r in reading._roles if r in origins and origins[r]["eligible"]
        )
        batches.setdefault(owner, []).append(ref)
    for role, refs in batches.items():
        protein = reading._cards_by_pin[reading._packet.entities[role]["ref"]]
        preview = {
            "protein_ref": protein.pinned_ref(),
            "ligand_deck_snapshot": deck.snapshot_id(),
            "reading_scope": {
                "rule": PLAN,
                "reading_snapshot": reviewed["reading_snapshot"],
                "role": role,
                "options": reviewed["options"],
                "origins": {
                    ref: {
                        r: reading._packet.entities[r]["ref"]
                        for r in reviewed["records"][ref]["roles"]
                    }
                    for ref in refs
                },
            },
            "endpoint": reviewed["options"]["endpoint"],
            "ligand_refs": refs,
            "acquire": {"ligand_refs": refs, "structure_ligands": "all"},
        }
        deck._prior_acquisition_traces = deck.acquisition_traces
        deck._acquisition_trace = None
        _acquire(protein, deck, preview, clients)
    return deck


def _record_states(answer):
    """Observations sharing a form stay distinct. Profile indices can move."""
    states = {}
    for index, row in enumerate(answer["value"] or ()):
        identity = row["identity"]
        sites = sorted({s["site_ligand_ref"] for s in row["binding_sites"]})
        assays = {m["molecule_ref"] for m in row["ligand_measurements"]}
        for ref in row["records"]:
            states[ref] = {
                "profile_index": index,
                "status": identity["status"],
                "anchors": list(identity["anchors"]),
                "associated_site_refs": sites
                if ref in assays and identity["status"] == "anchored"
                else [],
            }
    return states


def changes(previous, answers):
    """Match provider records, independent of the previous and new grouping order."""
    roles = {}
    for role, original in _profiles(previous).items():
        current = answers[role]["ligand_profiles"]
        before, after = _record_states(original), _record_states(current)
        changed = {}
        for ref in sorted(before.keys() | after.keys()):
            old, new = before.get(ref), after.get(ref)
            if (
                not old
                or not new
                or any(
                    old[k] != new[k]
                    for k in ("status", "anchors", "associated_site_refs")
                )
            ):
                changed[ref] = {"before": old, "after": new}
        roles[role] = {
            "before": _coverage(dict(_observations(original, "all", None, None))),
            "after": _coverage(dict(_observations(current, "all", None, None))),
            "changes": changed,
        }
    return {
        "rule": "reading_ligand_changes@1",
        "previous_snapshot": previous.snapshot_id(),
        "roles": roles,
    }


def recapture(reading, ligand_deck, molecular_system, coordinate_source):
    from .protein_reading import FORMAT, capture

    data = reading._deck.meta
    if ligand_deck is None or data["kind"] != FORMAT:
        raise ArgumentError(
            "Updating a reading needs a ligand Deck and a typed reading."
        )
    _profiles(reading)
    original = data["ligands"]
    if (
        (
            (original is not None and ligand_deck.snapshot_id() == original["snapshot"])
            or (
                original is None
                and not ligand_deck.cards
                and ligand_deck.meta == {"kind": KIND}
            )
        )
        and molecular_system is None
        and coordinate_source is None
    ):
        return reading
    indices = None
    if data["groups"] is not None:
        if molecular_system is None:
            raise ArgumentError(
                "Supply the original molecular system to check its saved groups."
            )
        indices = [group["group_index"] for group in data["groups"]]
    elif molecular_system is not None or coordinate_source is not None:
        raise ArgumentError("Adding new native observations requires a new capture.")

    mapping = None
    if data["comparison"] and data["comparison"]["position_pairs"] is not None:
        mapping = {
            r["subject"]["position"]: r["comparator"]["position"]
            for r in data["comparison"]["position_pairs"]
        }
    panel = reading.input_deck
    explicit = reading.proteins if panel is None else {}
    return capture(
        reading._packet.query,
        explicit.get("subject"),
        explicit.get("comparator"),
        dict.fromkeys(reading.list_properties(), True),
        ligand=reading.ligand_ref,
        ligand_deck=ligand_deck,
        tiles=reading.tiles,
        mapping=mapping,
        input_deck=panel,
        molecular_system=molecular_system,
        coordinate_source=coordinate_source,
        group_indices=indices,
        previous=reading,
    )
