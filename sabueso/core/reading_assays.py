"""Trace measured forms and their source records in a saved protein reading."""

from collections import defaultdict

from sabueso._private.argdigest.argument.assay_description import (
    digest_assay_description,
)
from sabueso._private.argdigest.argument.assay_variant import digest_assay_variant
from sabueso._private.argdigest.argument.endpoint import digest_endpoint
from sabueso._private.argdigest.argument.ligand_ref import digest_ligand_ref
from sabueso._private.argdigest.argument.pubmed import digest_pubmed
from sabueso._private.argdigest.argument.role import digest_role

from .errors import ArgumentError, StorageError
from .ligand_assay import selection_context
from .ligand_profile_table import _member, _profile
from .ligand_report import ENDPOINT_KINDS
from .ligand_table import _measurement, _selected
from .protein_table import ProteinTable
from .snapshot import canonical_json
from .tables import _protein_context

RULE = "saved_protein_assays@1"


def _counterparts(reading):
    """Check the stored form and endpoint indices before exposing cross-role pointers."""
    from .protein_reading import _compare_ligands

    if len(reading._roles) == 1:
        return {}
    data = reading._deck.meta
    comparison = data["comparison"]["ligands"]
    if canonical_json(comparison) != canonical_json(_compare_ligands(data["answers"])):
        raise StorageError(
            "Saved assay pointers disagree with the retained forms and measurements."
        )
    result = {}
    for pair in comparison["profiles"]:
        for endpoint in pair["endpoints"]:
            for role, other in (("subject", "comparator"), ("comparator", "subject")):
                targets = [{"role": other, **pointer} for pointer in endpoint[other]]
                for pointer in endpoint[role]:
                    result[
                        role, pointer["profile_index"], pointer["measurement_index"]
                    ] = targets
    return result


def _rows(role, answer, counterparts, matching):
    citations = defaultdict(list)
    for source in answer.sources:
        for index in source.item_indices:
            citations[index].append(source)
    context = _protein_context([answer])
    for index in matching:
        profile = answer.value[index]
        sources = citations[index]
        details = _profile(profile)
        for j, item in enumerate(profile["ligand_measurements"]):
            ids = set(item["source_assertion_ids"])
            direct = [
                c
                for c in sources
                if c.assertion_id in ids and c.capture_ref == answer.subject_ref
            ]
            if not ids or {c.assertion_id for c in direct} != ids:
                raise StorageError("A saved measurement lacks its original citations.")
            others = counterparts.get((role, index, j))
            yield {
                **context,
                **details,
                **_measurement(item),
                "role": role,
                "profile_index": index,
                "measurement_index": j,
                "measurement": item,
                "sources": direct,
                "profile_sources": sources,
                "identity": profile["identity"],
                "binding_sites": profile["binding_sites"],
                "other_role": [dict(p) for p in others] if others is not None else None,
                "other_count": None if others is None else len(others),
            }


def _matches(row, filters):
    if not _selected(row, filters["endpoint"]):
        return False
    pmid = filters["pubmed"]
    if pmid is not None and not (row["pubmed_supported"] and row["pubmed"] == pmid):
        return False
    variant = filters["assay_variant"]
    if variant is not None and row["assay_variant"] != variant:
        return False
    description = filters["assay_description"]
    return description is None or (
        row["assay_description_status"] == "reported"
        and description.casefold() in row["assay_description"].casefold()
    )


def _publication_steps(role, profiles, matching, rows):
    """Offer a wider local query when a form selection hides a cited record."""
    selected = {
        (row["pubmed"], row["type"])
        for row in rows
        if row["pubmed_supported"] and row["pubmed"] and row["type"] in ENDPOINT_KINDS
    }
    if not selected:
        return []
    included = set(matching)
    outside = set()
    for i, profile in enumerate(profiles):
        if i in included:
            continue
        for item in profile["ligand_measurements"]:
            if (item.get("assay_context") or {}).get("pubmed_supported"):
                key = (
                    (item.get("document_record") or {}).get("pubmed"),
                    item.get("type"),
                )
                if key in selected:
                    outside.add(key)
    return [
        {
            "method": "assays",
            "options": {"role": role, "pubmed": pmid, "endpoint": endpoint},
            "summary": f"Review other forms for PMID {pmid} and {endpoint} with reading.assays.",
        }
        for pmid, endpoint in sorted(outside)
    ]


def assays(
    reading, *, role, ligand_ref, endpoint, pubmed, assay_description, assay_variant
):
    if role is not None and digest_role(role) not in reading._roles:
        raise ArgumentError("No comparator was captured.")
    filters = {
        "role": role,
        "ligand_ref": digest_ligand_ref(
            ligand_ref, caller=__name__, view="ligand_profiles"
        ),
        "endpoint": digest_endpoint(endpoint),
        "pubmed": digest_pubmed(pubmed),
        "assay_description": digest_assay_description(assay_description),
        "assay_variant": digest_assay_variant(assay_variant),
    }
    answers = {
        key: reading.get(role=key, ligand_profiles=True, output="both")
        for key in reading._roles
    }
    counterparts = _counterparts(reading)
    # A provider record can select an additional profile on the other protein
    # only through an unambiguous, verified form in this capture.
    matches = [
        p
        for answer in answers.values()
        for p in answer.value or ()
        if ligand_ref is not None and _member(p, ligand_ref)
    ]
    anchors = {p["ligand_ref"] for p in matches}
    verified = all(
        p["identity"]["status"] == "anchored"
        and p["identity"]["anchors"] == [p["ligand_ref"]]
        for p in matches
    )
    anchor = next(iter(anchors)) if verified and len(anchors) == 1 else None
    table = ProteinTable()
    inputs = []
    steps = []
    for key, answer in answers.items():
        if role is not None and key != role:
            continue
        profiles = answer.value or ()
        matching = [
            i
            for i, p in enumerate(profiles)
            if _member(p, ligand_ref)
            or (
                anchor
                and p["identity"]["status"] == "anchored"
                and p["identity"]["anchors"] == [anchor]
            )
        ]
        candidates = list(_rows(key, answer, counterparts, matching))
        start = len(table)
        table.extend(row for row in candidates if _matches(row, filters))
        if ligand_ref is not None:
            steps.extend(_publication_steps(key, profiles, matching, table[start:]))
        overlap = selection_context(table[start:])
        if overlap:
            for group in overlap["shared_values"]:
                group["row_indices"] = [start + i for i in group["row_indices"]]
        inputs.append(
            {
                "role": key,
                "protein_ref": answer.subject_ref,
                "status": answer.status,
                "reason": answer.reason,
                "coverage": answer.coverage,
                "request_gaps": answer.request_gaps,
                "binding": answer.binding,
                "profiles": len(profiles),
                "matching_profiles": matching,
                "measurements": sum(len(p["ligand_measurements"]) for p in profiles),
                "candidates": len(candidates),
                "matched": len(table) - start,
                "candidate_context": selection_context(candidates),
                "assay_context": overlap,
            }
        )
    table._selection = {
        "rule": RULE,
        "property": "saved_assays",
        "snapshot": reading.snapshot_id(),
        "filters": filters,
        "resolved_anchor": anchor,
        "matched": len(table),
        "inputs": inputs,
        "summary": "Individual measurements from the retained ligand profiles."
        if table
        else "No captured measurements matched. Check profile and source coverage.",
        "next_steps": steps,
    }
    return table
