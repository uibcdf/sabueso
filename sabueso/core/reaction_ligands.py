"""Connect reaction occurrences to independent observations of the same tested form."""

from copy import deepcopy
from dataclasses import replace

from . import reaction_participants
from .effect_properties import _citations_for, _coverage, _state
from .ligand_observations import (
    _identity_index,
    _observations,
    _site,
    _verified_measurement,
    _verified_site,
)

RULE = "reaction_ligand_links@1"
KEY = "reaction_ligand_links"


def _status(rows, problems, kind, coverage):
    if "conflicting_identity" in problems.values():
        return "partial" if rows else "conflicting_identity"
    if "unverified_" + kind in problems.values():
        return "partial" if rows else "unverified"
    if rows:
        return "linked"
    states = {
        r["state"]
        for r in coverage
        if (r["area"] == "relationships.has_bioactivity") == (kind == "measurement")
    }
    for status in ("conflicting", "partial", "unavailable"):
        if status in states:
            return status
    return "not_linked" if states & {"known", "not_stated"} else "not_queried"


def _match(card, ref, observations, links, anchors, coverage):
    linked = {"binding_sites": [], "ligand_measurements": []}
    support = []
    problems = {}
    if ref:
        for record in sorted({ref, *observations}):
            if record != ref and not anchors[ref].intersection(anchors[record]):
                continue
            if links.get(record):
                support.append(
                    {
                        "record": record,
                        "deck_links": links[record],
                        "anchors": sorted(anchors[record]),
                    }
                )
            if len(anchors[ref]) > 1 or len(anchors[record]) > 1:
                problems[record] = "conflicting_identity"
                continue
            if record not in observations:
                continue
            basis = "same_chebi_record" if record == ref else "same_standard_inchikey"
            for site in observations[record]["binding_sites"]:
                if _verified_site(card, site):
                    linked["binding_sites"].append(_site(site, record, basis))
                else:
                    problems[record] = "unverified_site"
            for row in observations[record]["ligand_measurements"]:
                if _verified_measurement(card, row):
                    linked["ligand_measurements"].append(dict(row, link_basis=basis))
                else:
                    problems[record] = "unverified_measurement"
    status = (
        "no_molecule_ref"
        if not ref
        else "conflicting"
        if "conflicting_identity" in problems.values()
        else "partial"
        if problems
        else "linked"
        if any(linked.values())
        else "not_linked"
    )
    return dict(
        **linked,
        link_rule=RULE,
        identity={"status": status, "support": support, "problems": problems},
        site_status=_status(linked["binding_sites"], problems, "site", coverage)
        if ref
        else "no_molecule_ref",
        measurement_status=_status(
            linked["ligand_measurements"], problems, "measurement", coverage
        )
        if ref
        else "no_molecule_ref",
        link_scope="ligand_only" if any(linked.values()) else None,
    )


def read(card, pin, readings, *, cite):
    """Preserve participant order, directional contexts and unmatched occurrences."""
    parts = reaction_participants.read(card, pin, cite=False)
    if not parts.value:
        return replace(parts, selection_rule=RULE)
    report = readings.report(card, pin, KEY)
    observations = _observations(report, readings.sites(card, pin, report))
    related = [
        r
        for r in _coverage(report, KEY)
        if r["area"] != "relationships.has_bioactivity"
        or r["source"] in {"ChEMBL", "BindingDB"}
    ]
    links, anchors = _identity_index(card, readings.deck)
    for record in observations:
        if record.startswith("inchikey:"):
            anchors[record].add(record)
    matched = {}
    rows = []
    for part in parts.value:
        ref = part["molecule_ref"]
        if ref not in matched:
            matched[ref] = _match(card, ref, observations, links, anchors, related)
        rows.append(dict(part, **deepcopy(matched[ref])))
    coverage = parts.coverage + related
    status = _state(card, report, KEY, rows, coverage)
    states = {r["identity"]["status"] for r in rows}
    if "conflicting" in states:
        status = "conflicting"
    elif status == "known" and ("partial" in states or parts.status == "partial"):
        status = "partial"
    return replace(
        parts,
        value=rows,
        coverage=coverage,
        status=status,
        selection_rule=RULE,
        sources=_citations_for(card, pin, readings.deck, KEY, rows, report)
        if cite
        else [],
    )
