"""Flat, source-preserving measurement rows from a ligand_site_links reading."""

from __future__ import annotations

from collections import Counter
from copy import deepcopy

from sabueso._private.argdigest import arg_digest

from .errors import ArgumentError
from .ligand_assay import columns as assay_columns
from .ligand_assay import result_status, selection_context
from .ligand_report import ENDPOINT_GROUPS
from .protein_table import LigandTable, project_table
from .tables import (
    _identity_assertions,
    _join,
    _protein_context,
    _scope,
    _uncertainty_columns,
    _unique,
)

RULE = "ligand_measurement_table@1"


def _selected(measurement, endpoint):
    if endpoint is None:
        return True
    if endpoint == "other":
        return measurement["endpoint_kind"] == "other"
    return measurement["type"] in ENDPOINT_GROUPS.get(endpoint, (endpoint,))


def _measurement(m):
    document = m.get("document_record") or {}
    assay = m.get("assay_record") or {}
    return {
        "molecule_ref": m["molecule_ref"],
        "parent_ref": m.get("parent_ref"),
        "assay_description": assay.get("description"),
        "assay_variant": assay.get("variant_mutation"),
        **assay_columns(m),
        "type": m["type"],
        "relation": m["relation"],
        "normalized": m["normalized"],
        "normalized_upper": m["normalized_upper"],
        "test_concentration": m.get("test_concentration"),
        "result_status": result_status(m),
        "reported_action": (m["reported_action"] or {}).get("action_type"),
        "source": m["source"],
        "activity_id": m["activity_id"],
        "assay": m.get("assay"),
        "document": m.get("document"),
        "pubmed": document.get("pubmed"),
        "doi": document.get("doi"),
        "relationship_id": m["relationship_id"],
        "target_ref": m["target_scope"]["subject_ref"],
        "source_assertion_ids": _join(m["source_assertion_ids"]),
        "value": m["value"],
        "stated_value": m["reported_measurement"].get("stated_value"),
        "units": m["units"],
        "group": m["group"],
        "copy": m["copy"],
        "endpoint_kind": m["endpoint_kind"],
        **_uncertainty_columns(m.get("uncertainty")),
    }


def _comparison(form):
    identity = form["identity"]
    return {
        "measurement_status": form["measurement_status"],
        "unverified_relationship_ids": _join(form["unverified_relationship_ids"]),
        "identity_status": identity["status"],
        "anchors": _join(identity["anchors"]),
        "identity_assertion_ids": _identity_assertions([identity]),
        "site_status": form["site_status"],
        "link_scope": form["link_scope"],
        **_site_columns(form["binding_sites"]),
    }


def _site_columns(sites):
    """Summarize independent site support without multiplying the observations."""
    return {
        "site_sources": _unique(s["source"] for s in sites),
        "site_kinds": _unique(s["kind"] for s in sites),
        "site_ligand_refs": _unique(s["ligand_ref"] for s in sites),
        "site_positions": _unique(p for s in sites for p in s["positions"] or ())
        or None,
        "site_structures": _unique(p for s in sites for p in s["structures"] or ()),
        "site_assertion_ids": _unique(
            key for s in sites for key in s["source_assertion_ids"]
        ),
        "reference_assertion_ids": _unique(
            key for s in sites for key in s["reference_assertion_ids"]
        ),
    }


def _copies(cells):
    """Combine chemical matches separately from exact protein-to-ligand contacts."""
    checks = []
    matches = []
    pairs = []
    for answer, form in cells:
        if "ligand_copies" not in form:
            continue
        check = form["ligand_copies"]
        checks.append(check)
        matches.extend(check["matches"])
        protein = answer.binding["molecule_index"]
        for site in form["binding_sites"]:
            instance = site.get("ligand_copies") or {}
            for copy in instance.get("matches", ()):
                if copy in check["matches"]:
                    pairs.append(f"{protein}:{copy['molecule_index']}")
    presence = "unverified" if checks else "not_checked"
    return {
        "presence": "verified" if matches else presence,
        "copy_status": _unique(c["status"] for c in checks),
        "copy_reasons": _unique(c["reason"] for c in checks),
        "ligand_indices": _unique(c["molecule_index"] for c in matches),
        "ligand_labels": _unique(c["label_asym_id"] for c in matches),
        "contact_pairs": _unique(pairs),
        "ligand_card_refs": _unique(c["card_ref"] for c in matches),
        "copy_assertion_ids": _unique(
            key
            for c in matches
            for key in (*c["source_assertion_ids"], *c["tile_source_assertion_ids"])
        ),
    }


def _forms(answers):
    """Group only copies of the same captured comparison within one reading."""
    groups = {}
    for answer in answers:
        scope = _scope(answer)
        for form in answer.value or ():
            if not form["ligand_measurements"]:
                continue
            cells = groups.setdefault((scope, form["molecule_ref"]), [])
            if cells:
                original = cells[0][1]
                same_measurements = (
                    original["ligand_measurements"] == form["ligand_measurements"]
                )
                if not same_measurements or _comparison(original) != _comparison(form):
                    raise ArgumentError(
                        argument="ligand_reading",
                        reason="copies disagree on the source comparison for one tested form",
                    )
            cells.append((answer, form))
    return groups.values()


def _site_availability(sites, status):
    if sites:
        return "linked"
    return "not_linked" if status == "not_linked" else "unresolved"


def _site_group(form):
    return _site_availability(form["binding_sites"], form["site_status"])


def _project_ligands(name, reading, project, *, explain_empty=None, **filters):
    """Explain the site filter only on observations meeting all other criteria."""
    excluded = Counter()
    examples = []
    answers = reading if isinstance(reading, (list, tuple)) else [reading]
    same_capture = len({_scope(a) for a in answers}) == 1

    def select(answers, site, **options):
        # Both projectors have already checked identity, copy agreement and
        # every other selector. Never widen the requested result itself.
        for availability, row in project(answers, **options):
            if site is None or availability == site:
                yield deepcopy(row)
            else:
                excluded[row["site_status"]] += 1
                if len(examples) < 3:
                    examples.append(deepcopy(row))

    def explain(answers, selected):
        result = explain_empty(answers, selected) if explain_empty else {}
        if selected.get("site") == "linked" and excluded:
            status = next(iter(excluded)) if len(excluded) == 1 else "mixed_coverage"
            summary = {
                "not_linked": "No matching ligand identity was found among the site records compared here.",
                "unresolved_identity": "The chemical identities needed to compare ligands with site records are incomplete.",
                "not_queried": "The relevant site sources have not been queried.",
                "not_stated": "The sources checked did not report a comparable site.",
                "conflicting_identity": "The retained chemical identities disagree.",
                "unavailable": "The requested site information was unavailable.",
                "partial": "The site information is incomplete.",
                "unverified": "The retained records could not verify a site link.",
                "mixed_coverage": "Site support differs across the selected observations.",
            }.get(status, f"The captured site status is {status}.")
            if status == "not_linked" and same_capture:
                scope = (answers[0].binding or {}).get("pdb_entry_scope")
                if scope:
                    entries = scope["entries"]
                    checked = sum(
                        row["component_status"] in {"reported", "empty", "stated_null"}
                        for row in entries
                    )
                    noun = "entry" if len(entries) == 1 else "entries"
                    summary += (
                        f" RCSB component responses are available for {checked} of "
                        f"{len(entries)} UniProt-listed PDB {noun}."
                    )
            result.update(
                reason=status,
                summary=summary,
                site_status_counts=dict(excluded),
                suggestions={},
            )
        return result

    rows = project_table(name, reading, select, explain_empty=explain, **filters)
    if excluded:
        rows._selection["site_filter"] = {
            "rule": "ligand_site_filter@1",
            "same_capture": same_capture,
            "before": len(rows) + sum(excluded.values()),
            "excluded_by_status": dict(excluded),
            "examples": examples,
            "filters_without_site": {
                k: v for k, v in rows._selection["filters"].items() if k != "site"
            },
        }
    if rows and same_capture:
        if context := selection_context(rows):
            rows._selection["assay_context"] = context
    return rows


def _rows(answers, endpoint, presence):
    for cells in _forms(answers):
        _, form = cells[0]
        site_group = _site_group(form)
        measurements = [
            m for m in form["ligand_measurements"] if _selected(m, endpoint)
        ]
        if not measurements:
            continue
        copies = _copies(cells)
        if presence == "contact":
            if not copies["contact_pairs"]:
                continue
        elif presence is not None and copies["presence"] != presence:
            continue
        context = {
            **_comparison(form),
            **copies,
            **_protein_context([a for a, _ in cells]),
            "rule": RULE,
        }
        for m in measurements:
            yield site_group, {**_measurement(m), **context}


@arg_digest()
def ligand_table(
    ligand_reading, *, endpoint=None, site=None, presence=None, skip_digestion=False
) -> LigandTable:
    """Tabulate one detailed ligand_site_links reading, once per source measurement.

    Supply the answer or column returned with `output="both"`. Filter by
    endpoint (e.g. Kd, Ki, IC50, Inhibition, affinity or inhibition_assays), site
    (linked, not_linked or unresolved) and presence (verified, contact,
    unverified or not_checked). A verified chemical match can lack a contact.
    Inspect the detailed answers for coverage, rejected records and per-site
    positions. When the site filter excludes rows, rows.explain()["site_filter"]
    includes up to three examples. Use rows.review_assays() for selected assays.
    This projection makes no requests.
    """
    return _project_ligands(
        "ligand_site_links",
        ligand_reading,
        _rows,
        endpoint=endpoint,
        site=site,
        presence=presence,
    )


def protein_table(proteins, endpoint, site, presence, options):
    """Use the same argument checks before constructing any query."""
    from sabueso._private.argdigest.argument.endpoint import digest_endpoint
    from sabueso._private.argdigest.argument.presence import digest_presence
    from sabueso._private.argdigest.argument.site import digest_site

    for key in ("output", "return_indices"):
        if key in options:
            raise ArgumentError(argument=key, reason="a ligand table returns flat rows")
    endpoint = digest_endpoint(endpoint)
    site = digest_site(site)
    presence = digest_presence(presence)
    reading = proteins.ligand_site_links(output="both", **options)
    return ligand_table(reading, endpoint=endpoint, site=site, presence=presence)
