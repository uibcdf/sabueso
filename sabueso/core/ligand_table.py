"""Flat, source-preserving measurement rows from a ligand_site_links reading."""

from __future__ import annotations

from copy import deepcopy

from sabueso._private.argdigest import arg_digest

from .errors import ArgumentError
from .ligand_report import ENDPOINT_GROUPS
from .tables import _join, _uncertainty_columns

RULE = "ligand_measurement_table@1"


def _unique(values):
    """Keep selection order, including index zero."""
    return _join(list(dict.fromkeys(v for v in values if v is not None)))


def _selected(measurement, endpoint):
    if endpoint is None:
        return True
    if endpoint == "other":
        return measurement["endpoint_kind"] == "other"
    return measurement["type"] in ENDPOINT_GROUPS.get(endpoint, (endpoint,))


def _measurement(m):
    document = m.get("document_record") or {}
    return {
        "molecule_ref": m["molecule_ref"],
        "type": m["type"],
        "relation": m["relation"],
        "normalized": m["normalized"],
        "normalized_upper": m["normalized_upper"],
        "test_concentration": m.get("test_concentration"),
        "result_status": m["result_status"],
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
    sites = form["binding_sites"]
    identity = form["identity"]
    return {
        "measurement_status": form["measurement_status"],
        "unverified_relationship_ids": _join(form["unverified_relationship_ids"]),
        "identity_status": identity["status"],
        "anchors": _join(identity["anchors"]),
        "identity_assertion_ids": _unique(
            key
            for support in identity["support"]
            for link in support["deck_links"]
            for key in link["source_assertion_ids"]
        ),
        "site_status": form["site_status"],
        "link_scope": form["link_scope"],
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


def _scope(answer):
    """Identify the same protein, ligand Deck and native capture across copies."""
    binding = answer.binding or {}
    coordinate = binding.get("coordinate") or {}
    return (
        answer.subject_ref,
        binding.get("ligand_deck_snapshot"),
        "molecule_index" in binding,
        coordinate.get("tile_ref"),
        coordinate.get("file_sha256"),
    )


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


def _site_group(form):
    if form["binding_sites"]:
        return "linked"
    return "not_linked" if form["site_status"] == "not_linked" else "unresolved"


def _rows(answers, endpoint, site, presence):
    for cells in _forms(answers):
        answer, form = cells[0]
        site_group = _site_group(form)
        if site is not None and site != site_group:
            continue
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
        binding = answer.binding or {}
        coordinate = binding.get("coordinate") or {}
        context = {
            **_comparison(form),
            **copies,
            "reading_status": answer.status,
            "reading_reason": answer.reason,
            "protein_indices": _unique(
                (a.binding or {}).get("molecule_index") for a, _ in cells
            ),
            "member_indices": _unique(i for a, _ in cells for i in a.member_indices),
            "entry": coordinate.get("entry"),
            "file_sha256": coordinate.get("file_sha256"),
            "tile_ref": coordinate.get("tile_ref"),
            "protein_ref": answer.subject_ref,
            "ligand_deck_snapshot": binding.get("ligand_deck_snapshot"),
            "rule": RULE,
        }
        for m in measurements:
            # In-place unit conversion must leave the reusable answer unchanged.
            yield {**deepcopy(_measurement(m)), **context}


@arg_digest()
def ligand_table(
    ligand_reading, *, endpoint=None, site=None, presence=None, skip_digestion=False
) -> list[dict]:
    """Tabulate one detailed ligand_site_links reading, once per source measurement.

    Supply the answer or column returned with `output="both"`. Filter by
    endpoint (e.g. Kd, Ki, IC50, Inhibition, affinity or inhibition_assays), site
    (linked, not_linked or unresolved) and presence (verified, contact,
    unverified or not_checked). A verified chemical match can lack a contact.
    Inspect the detailed answers for coverage, rejected records and per-site
    positions. This projection makes no requests.
    """
    answers = (
        ligand_reading
        if isinstance(ligand_reading, (list, tuple))
        else [ligand_reading]
    )
    return list(_rows(answers, endpoint, site, presence))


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
