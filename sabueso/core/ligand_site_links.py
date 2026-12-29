"""Compare exact chemical records in direct assays or enzyme roles with independent sites."""

from collections import defaultdict
from copy import deepcopy

from sabueso._private.argdigest.argument.ligand_refs import is_ligand_ref

from .effect_properties import _citations_for, _coverage, _state
from .ligand_observations import (
    _identity_index,
    _observations,
    _site,
    _site_observations,
    _verified_measurement,
    _verified_site,
)
from .molecular_properties import PropertyAnswer

KEY = "ligand_site_links"
RULE = "protein_ligand_site_links@1"
ACTIVITY = "relationships.has_bioactivity"


def _unmatched_status(coverage, site_records, anchors, unsupported):
    """A negative comparison needs comparable chemical records on both sides."""
    states = {c["state"] for c in coverage if c["area"] != ACTIVITY}
    for state in ("conflicting", "partial", "unavailable"):
        if state in states:
            return state
    if unsupported:
        return "unverified"
    if not site_records:
        state = next(
            (
                r["state"]
                for r in coverage
                if r["area"] == "relationships.has_ligand_site"
            ),
            "not_queried",
        )
        return "not_stated" if state == "known" else state
    if any(len(anchors[r]) != 1 for r in site_records):
        return "unresolved_identity"
    return "not_linked"


def _compare(card, ref, observations, links, anchors, sites_by_anchor, unmatched):
    """Keep one tested record per row, including failed comparisons."""
    measurements = []
    rejected = []
    for m in observations[ref]["ligand_measurements"]:
        if _verified_measurement(card, m):
            measurements.append(m)
        else:
            rejected.append(m["relationship_id"])

    return {
        "molecule_ref": ref,
        "measurement_status": "verified"
        if not rejected
        else "partial"
        if measurements
        else "unverified",
        "unverified_relationship_ids": rejected,
        "ligand_measurements": measurements,
        **_match_sites(
            ref, links, anchors, sites_by_anchor, unmatched, verified=bool(measurements)
        ),
    }


def _match_sites(ref, links, anchors, sites_by_anchor, unmatched, *, verified):
    """A role and an assay use the same chemical comparison, with independent support."""
    keys = anchors[ref]
    support = {ref}
    sites = []
    issues = {}
    for key in sorted(keys):
        for site_ref, site, site_verified in sites_by_anchor[key]:
            support.add(site_ref)
            if len(keys) > 1 or len(anchors[site_ref]) > 1:
                issues[site_ref] = "conflicting_identity"
            elif not site_verified:
                issues[site_ref] = "unverified"
            elif verified:
                sites.append(_site(site, site_ref, "same_standard_inchikey"))

    if not verified:
        status = "unverified"
    elif len(keys) > 1:
        status = "conflicting_identity"
    elif not keys:
        status = "unresolved_identity"
    elif sites:
        status = "partial" if issues else "linked"
    elif issues:
        status = (
            "conflicting_identity"
            if "conflicting_identity" in issues.values()
            else "unverified"
        )
    else:
        status = unmatched

    return {
        "identity": {
            "status": "conflicting"
            if len(keys) > 1
            else "anchored"
            if keys
            else "unresolved",
            "anchors": sorted(keys),
            "support": [
                {
                    "record": record,
                    "deck_links": deepcopy(links[record]),
                    "anchors": sorted(anchors[record]),
                }
                for record in sorted(support)
                if links.get(record)
            ],
            "problems": issues,
        },
        "binding_sites": deepcopy(sites),
        "site_status": status,
        "link_scope": "ligand_only" if sites else None,
    }


def _requestable_site(site):
    """Only supported component sources can supply a ligand Deck selection."""
    return site["source"] in {"PDBe-KB", "RCSB PDB"}


def _index_sites(card, observations, anchors, site_records):
    sites_by_anchor = defaultdict(list)
    site_support = defaultdict(set)
    unsupported = set()
    eligible = set()
    for ref in site_records:
        if ref.startswith("inchikey:"):
            anchors[ref].add(ref)
        for site in observations[ref]["binding_sites"]:
            verified = _verified_site(card, site)
            if not verified:
                unsupported.add(ref)
            else:
                site_support[ref].update(site["source_assertion_ids"])
                if _requestable_site(site):
                    eligible.add(ref)
            for key in anchors[ref]:
                sites_by_anchor[key].append((ref, site, verified))
    return sites_by_anchor, site_support, unsupported, eligible


def link_compound_sites(card, deck, report, sites, rows):
    """Add independent sites of chemically identified enzyme participants."""
    namespaces = {"BRENDA": "brenda", "SABIO-RK": "sabio_rk"}
    roles = [
        (row, f"{namespaces[row['source']]}.compound:{row['compound_id']}")
        for row in rows
        if row["source"] in namespaces and row.get("compound_id")
    ]
    if deck is None or not roles:
        return set()
    links, anchors = _identity_index(card, deck)
    identified = [(row, ref) for row, ref in roles if links.get(ref)]
    if not identified:
        return set()
    observations = _site_observations(sites)
    records = sorted(observations)
    index, _, unsupported, _ = _index_sites(card, observations, anchors, records)
    unmatched = _unmatched_status(
        _coverage(report, "binding_sites"), records, anchors, unsupported
    )
    for row, ref in identified:
        match = _match_sites(ref, links, anchors, index, unmatched, verified=True)
        row["site_scope"] = match.pop("link_scope")
        row["ligand_ref"] = next(iter(anchors[ref])) if len(anchors[ref]) == 1 else ref
        row.update(match)
    return {row["source"] for row, _ in identified}


def read(card, pin, readings, *, cite):
    report = readings.report(card, pin, KEY)
    sites = readings.sites(card, pin, report)
    observations = _observations(report, sites)
    tested = sorted(r for r, o in observations.items() if o["ligand_measurements"])
    site_records = sorted(r for r, o in observations.items() if o["binding_sites"])
    coverage = [
        r
        for r in _coverage(report, KEY)
        if r["area"] != ACTIVITY or r["source"] in {"ChEMBL", "BindingDB"}
    ]
    if not tested:
        assays = [r for r in coverage if r["area"] == ACTIVITY]
        status = _state(card, report, KEY, [], assays)
        return PropertyAnswer(
            [] if status == "not_stated" else None,
            status=status,
            coverage=coverage,
            selection_rule=RULE,
        )

    links, anchors = _identity_index(card, readings.deck)
    sites_by_anchor, site_support, unsupported, eligible = _index_sites(
        card, observations, anchors, site_records
    )
    unmatched = _unmatched_status(coverage, site_records, anchors, unsupported)
    rows = [
        _compare(card, ref, observations, links, anchors, sites_by_anchor, unmatched)
        for ref in tested
    ]

    missing = sorted(r for r in observations if not anchors[r])
    conflicts = sorted(r for r in observations if len(anchors[r]) > 1)
    # Only records present on this protein and admitted by ligand_deck can
    # be requested. A ChEBI annotation needs its own molecular Card.
    eligible.update(row["molecule_ref"] for row in rows if row["ligand_measurements"])
    eligible = {ref for ref in eligible if is_ligand_ref(ref)}
    binding = {
        "ligand_deck_snapshot": report["ligand_deck_snapshot"],
        "pdb_entry_scope": readings.pdb_inventory(card, pin) if cite else None,
        # A site record can also be a tested form. Keep its independent
        # support even when no chemical bridge has been established yet.
        "site_record_assertions": {
            ref: sorted(ids) for ref, ids in site_support.items()
        },
        "unmatched_site_status": unmatched,
        "missing_ligand_refs": [r for r in missing if r in eligible],
        "other_unresolved_refs": [r for r in missing if r not in eligible],
        "conflicting_refs": conflicts,
        "unverified_site_refs": sorted(unsupported),
        "unidentified_site_count": len(sites)
        - sum(len(observations[r]["binding_sites"]) for r in site_records),
    }
    status = _state(card, report, KEY, rows, coverage)
    reason = None
    if conflicts:
        status, reason = "conflicting", "conflicting_ligand_identities"
    elif status != "conflicting":
        if unsupported or any(r["unverified_relationship_ids"] for r in rows):
            status, reason = "partial", "unverified_ligand_observations"
        elif missing:
            status, reason = "partial", "missing_ligand_identities"
        elif unmatched == "not_queried":
            status = "partial"
    return PropertyAnswer(
        rows,
        _citations_for(card, pin, readings.deck, KEY, rows, report) if cite else [],
        status=status,
        reason=reason,
        selection_rule=RULE,
        coverage=coverage,
        binding=binding,
    )
