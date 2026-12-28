"""Local planning for exact tested forms and independently reported site ligands."""

from collections import Counter
from copy import deepcopy

from sabueso._private.argdigest import arg_digest

from .errors import ArgumentError
from .ligand_table import _selected, _site_group
from .tables import _scope

RULE = "ligand_deck_plan@1"
_PROVIDERS = {"chembl": "ChEMBL", "pdb.ligand": "PDB CCD", "bindingdb": "UniChem"}


def _requests(pending, sites, missing, conflicts, other):
    # A chemical lookup is useful only when both sides have a supported
    # record with an existing or requestable identity.
    tested = missing.intersection(pending)
    components = missing.intersection(sites) if pending else set()
    comparable = any(p["identity_status"] == "anchored" for p in pending.values())
    requested = []
    if (tested or comparable) and sites - conflicts - other:
        requested = sorted(tested | components)
    return tested, components, requested


def _provider(ref):
    return _PROVIDERS[ref.split(":", 1)[0]]


def _plan(answer, endpoint, selected):
    binding = answer.binding or {}
    coordinate = binding.get("coordinate") or {}
    counts = Counter()
    pending = {}
    rejected = []
    measurement_count = 0
    for form in answer.value or ():
        ref = form["molecule_ref"]
        if selected is not None and ref not in selected:
            continue
        rejected.extend(form["unverified_relationship_ids"])
        measurements = [
            m for m in form["ligand_measurements"] if _selected(m, endpoint)
        ]
        if not measurements:
            continue
        measurement_count += len(measurements)
        counts[form["site_status"]] += 1
        if _site_group(form) == "unresolved":
            pending[ref] = {
                "identity_status": form["identity"]["status"],
                "site_status": form["site_status"],
                "relationship_ids": [m["relationship_id"] for m in measurements],
                "source_assertion_ids": sorted(
                    {key for m in measurements for key in m["source_assertion_ids"]}
                ),
            }

    site_support = binding.get("site_record_assertions", {})
    sites = set(site_support)
    missing = set(binding.get("missing_ligand_refs", ()))
    conflicts = set(binding.get("conflicting_refs", ()))
    other = set(binding.get("other_unresolved_refs", ()))
    missing_tested, missing_sites, requested = _requests(
        pending, sites, missing, conflicts, other
    )
    if requested:
        status = "needs_records"
    elif pending or rejected or counts["partial"]:
        status = "review"
    elif measurement_count:
        status = "compared"
    else:
        status = "no_measurements"
    scope = sites.union(pending)
    return {
        "rule": RULE,
        "protein_ref": answer.subject_ref,
        "ligand_deck_snapshot": binding.get("ligand_deck_snapshot"),
        "tile_ref": coordinate.get("tile_ref"),
        "file_sha256": coordinate.get("file_sha256"),
        "endpoint": endpoint,
        "ligand_refs": sorted(selected) if selected is not None else None,
        "status": status,
        "reading_status": answer.status,
        "reading_reason": answer.reason,
        "measurement_count": measurement_count,
        "tested_record_count": sum(counts.values()),
        "site_status_counts": dict(counts),
        "pending": pending,
        "missing_tested_refs": sorted(missing_tested),
        "missing_site_refs": sorted(missing_sites),
        "records_by_source": dict(Counter(_provider(r) for r in requested)),
        "acquire": {"ligand_refs": requested, "structure_ligands": "all"}
        if requested
        else None,
        "other_unresolved_refs": sorted(other & scope),
        "conflicting_refs": sorted(conflicts & scope),
        "unverified_relationship_ids": rejected,
        "unverified_site_refs": binding.get("unverified_site_refs", []),
        "unidentified_site_count": binding.get("unidentified_site_count"),
        "unmatched_site_status": binding.get("unmatched_site_status"),
        "site_record_assertions": site_support,
        "coverage": answer.coverage,
        "request_gaps": list(answer.request_gaps),
    }


@arg_digest()
def plan_ligand_deck(
    ligand_reading, *, endpoint=None, ligand_refs=None, skip_digestion=False
):
    """Preview chemical records needed to compare tested forms with reported sites.

    Pass a detailed ligand_site_links answer or its column from one reading.
    Limit the scope to an endpoint or exact tested records. A column returns
    one plan per distinct capture, including the contributing molecule indices.
    For an existing Deck use ``enrich_ligand_deck(card, deck, plan=plan)``.
    For a first acquisition use ``ligand_deck(card, **plan["acquire"])``
    only when the plan contains a request.
    Planning leaves the reading unchanged.
    """
    scalar = not isinstance(ligand_reading, (list, tuple))
    answers = [ligand_reading] if scalar else ligand_reading
    selected = set(ligand_refs) if ligand_refs is not None else None
    if selected is not None:
        known = {f["molecule_ref"] for a in answers for f in a.value or ()}
        if not selected or selected - known:
            raise ArgumentError(
                argument="ligand_refs",
                reason="select exact tested records in this reading",
            )

    groups = {}
    for answer in answers:
        binding = answer.binding or {}
        key = _scope(answer)
        if not answer.subject_ref:
            key += (binding.get("molecule_index"), answer.member_indices)
        plan = _plan(answer, endpoint, selected)
        original, members, copies = groups.setdefault(key, (plan, {}, {}))
        if original != plan:
            raise ArgumentError(
                argument="ligand_reading",
                reason="copies disagree on the ligand plan for one protein capture",
            )
        members.update(dict.fromkeys(answer.member_indices))
        if "molecule_index" in binding:
            copies[binding["molecule_index"]] = None

    plans = [
        dict(deepcopy(plan), member_indices=list(members), protein_indices=list(copies))
        for plan, members, copies in groups.values()
    ]
    return plans[0] if scalar else plans


def _profile_requests(answer, endpoint, ligand_ref):
    """Use only the direct assays and independent sites in a profile reading."""
    from sabueso._private.argdigest.argument.ligand_refs import is_ligand_ref

    from .ligand_profile_table import _member
    from .ligand_site_links import _requestable_site

    pending, sites, eligible, missing = {}, set(), set(), set()
    for profile in answer.value:
        identity = profile["identity"]["status"]
        if identity == "source_record":
            missing.update(profile["records"])
        for site in profile["binding_sites"]:
            ref = site["ligand_ref"]
            sites.add(ref)
            if _requestable_site(site):
                eligible.add(ref)
        if not _member(profile, ligand_ref) or profile["binding_sites"]:
            continue
        for assay in profile["ligand_measurements"]:
            if _selected(assay, endpoint):
                ref = assay["molecule_ref"]
                eligible.add(ref)
                pending[ref] = {"identity_status": identity}
    supported = {r for r in eligible if is_ligand_ref(r)}
    _, _, requested = _requests(
        pending, sites, missing & supported, set(), missing - supported
    )
    return sorted(pending), requested


def identity_step(answer, filters):
    """Describe a bounded comparison. The Card planner validates it on current inputs."""
    from .ligand_report import ENDPOINT_GROUPS, ENDPOINT_KINDS

    if (
        not answer.value
        or filters.get("category") not in (None, "assay")
        or any(key in filters for key in ("construct", "composition", "presence"))
    ):
        return None
    endpoint = filters.get("endpoint")
    if endpoint not in (None, "other", *ENDPOINT_GROUPS, *ENDPOINT_KINDS):
        return None
    if answer.property_name == "ligand_site_links":
        plan = _plan(answer, endpoint, None)
        if not plan["acquire"]:
            return None
        tested = sorted(plan["pending"])
        requested = plan["acquire"]["ligand_refs"]
    else:
        tested, requested = _profile_requests(
            answer, endpoint, filters.get("ligand_ref")
        )
    if not requested:
        return None
    records = {}
    for ref in requested:
        records.setdefault(_provider(ref), []).append(ref)
    options = {"ligand_refs": tested}
    if endpoint is not None:
        options["endpoint"] = endpoint
    noun = "record" if len(requested) == 1 else "records"
    return {
        "method": "plan_ligand_deck",
        "options": options,
        "sources": list(records),
        "records": records,
        "summary": f"Use card.plan_ligand_deck to check {len(requested)} missing {noun} from {', '.join(records)}.",
    }


def protein_plan(proteins, endpoint, ligand_refs, options):
    """Validate family shortcut filters before reading the protein."""
    from sabueso._private.argdigest.argument.endpoint import digest_endpoint
    from sabueso._private.argdigest.argument.ligand_refs import digest_ligand_refs

    endpoint = digest_endpoint(endpoint)
    ligand_refs = digest_ligand_refs(ligand_refs)
    for key in ("output", "return_indices"):
        if key in options:
            raise ArgumentError(
                argument=key, reason="a ligand plan includes its own indices"
            )
    reading = proteins.ligand_site_links(output="both", **options)
    return plan_ligand_deck(reading, endpoint=endpoint, ligand_refs=ligand_refs)
