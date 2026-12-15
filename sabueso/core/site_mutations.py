"""Compare source-bound sequence changes and sites on one canonical axis."""

from collections import defaultdict
from copy import deepcopy

RULE = "protein_site_mutations@1"


def _index(canonical, bindings, annotations):
    """Index occurrences, including repeated sites and multi-residue features."""
    sites = []
    by_position = defaultdict(list)
    unplaced = 0
    for field, observations in (
        ("binding_sites", bindings),
        ("functional_sites", annotations),
    ):
        for site in observations:
            if field == "binding_sites":
                supported = (
                    site["source_assertion_ids"]
                    and site["reference"] == canonical["sequence_ref"]
                    and site["sequence_versions"] == canonical["sequence_versions"]
                )
            else:
                if site["kind"] not in ("active_site", "family_site"):
                    continue
                supported = (
                    site["source_assertion_id"]
                    and site["scope"]["status"] == "comparable"
                    and site["scope"]["sequence_ref"] == canonical["sequence_ref"]
                )
            if not supported or not site["positions"]:
                unplaced += 1
                continue
            for p in site["positions"]:
                by_position[p].append(len(sites))
            sites.append((field, site))
    return sites, by_position, unplaced


def _problem(change, canonical, sequence):
    if canonical["status"] != "comparable":
        return canonical["reason"]
    if (
        not change["source_assertion_ids"]
        or not change["positions"]
        or change["reference"] != canonical["sequence_ref"]
    ):
        return "change_not_on_verified_reference"
    original = (change["annotation"].get("substitution") or {}).get("original")
    if original is not None and original != "".join(
        sequence[p - 1] for p in change["positions"]
    ):
        return "original_sequence_mismatch"
    return None


def compare(card, changes, bindings, report):
    """Retain the whole change even when the comparison cannot be made."""
    canonical = report["canonical_reference"]
    sequence = (card.get("sequence.primary") or {}).get("value")
    sites, by_position, unplaced = _index(
        canonical, bindings, report["annotated_sites"]
    )
    rows = []
    for change in changes:
        problem = _problem(change, canonical, sequence)
        compared = len(sites) if not problem else 0
        reason = problem
        if not reason and not sites:
            reason = "no_comparable_sites" if unplaced else "no_sites_in_reading"
        row = {
            **change,
            "positions": None if problem else change["positions"],
            "reference_assertion_ids": list(canonical["inputs"])
            if canonical["status"] == "comparable"
            else [],
            "sequence_versions": list(canonical["sequence_versions"] or ()),
            "binding_sites": [],
            "functional_sites": [],
            "site_comparison": {
                "rule": RULE,
                "basis": "shared_canonical_positions",
                "status": "not_computed"
                if not compared
                else "partial"
                if unplaced
                else "computed",
                "reason": reason,
                "compared_site_count": compared,
                "unplaced_site_count": unplaced,
            },
        }
        matches = defaultdict(list)
        for p in row["positions"] or ():
            for index in by_position.get(p, ()):
                matches[index].append(p)
        for index in sorted(matches):
            field, site = sites[index]
            row[field].append({**deepcopy(site), "matched": matches[index]})
        rows.append(row)
    return rows
