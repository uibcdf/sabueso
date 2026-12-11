"""Source-declared structural references for one exact RefSeq Card."""

from copy import deepcopy

from sabueso.core.errors import (
    ArgumentError,
    ConnectorError,
    NotArchivedError,
    OfflineError,
    RecordNotFoundError,
)
from sabueso.core.snapshot import canonical_json, digest
from sabueso.core.source_acquisition import capture_acquisitions
from sabueso.core.source_assertion_store import (
    generate_source_assertion_id,
    make_source_assertion,
)
from sabueso.mappings.mmdb import BATCH_SIZE, link_ids, summary_rows
from sabueso.mappings.refseq import EXACT
from sabueso.resolver.entity_resolver import UNIPROT_ACCESSION
from sabueso.tools.db import _archive, alphafold, mmdb, uniprot


def _anchor(card):
    node = card.get("identifiers.refseq") or {}
    accession = node.get("value")
    ids = node.get("source_assertion_ids") or []
    assertion = card.source_assertion_store.get(ids[0]) if len(ids) == 1 else None
    if (
        not isinstance(accession, str)
        or not EXACT.fullmatch(accession)
        or card.id != f"sabueso:protein:refseq:{accession}"
        or not assertion
        or ids[0]
        != generate_source_assertion_id(
            "NCBI RefSeq", accession, "identifiers.refseq", accession
        )
        or assertion.get("id") != ids[0]
        or assertion.get("subject_ref") != f"refseq:{accession}"
        or assertion.get("field_path") != "identifiers.refseq"
        or assertion.get("asserted_value") != accession
        or assertion.get("source", {}).get("name") != "NCBI RefSeq"
        or assertion.get("source", {}).get("record_id") != accession
    ):
        raise ArgumentError(
            "Use an exact RefSeq protein Card with its original accession assertion."
        )
    return accession, ids[0]


def _fact(source, subject, field, path, value):
    fact = make_source_assertion(
        field,
        deepcopy(value),
        source["source"],
        subject.split(":", 1)[1],
        source["retrieved_at"],
        subject_ref=subject,
    )
    fact["source_metadata"] = {
        "query": source["query"],
        "record_path": path,
        "source_version": source["version"],
    }
    if "record_sha256" in source:
        fact["source_metadata"]["record_sha256"] = source["record_sha256"]
    else:
        fact["source_metadata"]["response_digest"] = digest(
            canonical_json(source["record"])
        )
    return fact


def _failure(error):
    unavailable = isinstance(
        error, (NotArchivedError, OfflineError, RecordNotFoundError)
    ) or (getattr(error, "acquisition_outcome", None) == "unavailable")
    return {
        "status": "unavailable" if unavailable else "retrieval_failed",
        "reason": type(error).__name__,
    }


def _experimental(accession, client):
    report = {"scope": "protein_structure", "entries": [], "source_assertions": []}
    try:
        source = mmdb.get_structure_links(accession, client=client)
    except (ConnectorError, RecordNotFoundError) as error:
        return report | _failure(error)
    ids = link_ids(source["record"], accession)
    link = _fact(
        source,
        f"refseq:{accession}",
        "mmdb.protein_structure",
        ["linksets", 0],
        source["record"]["linksets"][0],
    )
    report["source_assertions"].append(link)
    report["mmdb_ids"] = ids
    report["links_truncated"] = source["truncated"]
    if not ids:
        return report | {"status": "absent"}
    requested = ids[:BATCH_SIZE]
    try:
        summaries = mmdb.get_summaries(requested, client=client)
    except (ConnectorError, RecordNotFoundError) as error:
        return report | {"status": "partial", "summaries": _failure(error)}
    seen = set()
    ambiguous = False
    for row in summary_rows(summaries["record"], requested):
        uid = row["uid"]
        ref = "pdb:" + row["pdbacc"].upper()
        ambiguous |= ref in seen
        seen.add(ref)
        fact = _fact(
            summaries,
            f"mmdb:{uid}",
            "mmdb.pdbacc",
            ["result", uid, "pdbacc"],
            row["pdbacc"],
        )
        report["source_assertions"].append(fact)
        report["entries"].append(
            {
                "entry_ref": ref,
                "mmdb_id": uid,
                "source_assertion_ids": [link["id"], fact["id"]],
            }
        )
    report["summaries"] = {
        "status": "partial" if len(requested) < len(ids) else "acquired",
        "uids": requested,
    }
    if ambiguous:
        return report | {"status": "ambiguous", "reason": "multiple_uids_for_entry"}
    if source["truncated"] or len(requested) < len(ids):
        return report | {"status": "partial", "reason": "bounded_lookup"}
    return report | {"status": "acquired"}


def _pointers(rows, accession):
    """Keep only literal RefSeq matches, including their declared isoform scope."""
    pointers = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ConnectorError("Malformed UniProtKB search row.")
        primary = row.get("primaryAccession")
        match = (
            UNIPROT_ACCESSION.fullmatch(primary) if isinstance(primary, str) else None
        )
        refs = row.get("uniProtKBCrossReferences")
        if (
            row.get("entryType")
            not in ("UniProtKB reviewed (Swiss-Prot)", "UniProtKB unreviewed (TrEMBL)")
            or not match
            or match["isoform"]
            or not isinstance(refs, list)
            or any(
                not isinstance(r, dict)
                or not isinstance(r.get("database"), str)
                or not isinstance(r.get("id"), str)
                or not r["id"]
                for r in refs
            )
        ):
            raise ConnectorError("Malformed UniProtKB cross-reference.")
        targets = [r for r in refs if r["database"] == "AlphaFoldDB"]
        for ref in refs:
            if ref["database"] == "RefSeq" and ref["id"] == accession:
                pointers.append(
                    {
                        "row_index": index,
                        "uniprot_accession": primary,
                        "isoform_id": ref.get("isoformId"),
                        "alphafold_ids": [r["id"] for r in targets],
                        "isoform_scoped": "isoformId" in ref
                        or any("isoformId" in target for target in targets),
                    }
                )
    return pointers


def _predicted(accession, uniprot_client, alphafold_client):
    report = {
        "scope": "uniprot_refseq_alphafolddb",
        "pointers": [],
        "source_assertions": [],
        "models": [],
        "model_status": "not_queried",
    }
    try:
        source = uniprot.get_refseq_links(accession, client=uniprot_client)
        page = source["record"]
        fact = _fact(source, f"refseq:{accession}", "uniprot.refseq_search", [], page)
        report["source_assertions"].append(fact)
        pointers = _pointers(page["results"], accession)
    except (ConnectorError, RecordNotFoundError) as error:
        return report | _failure(error)
    for pointer in pointers:
        pointer["source_assertion_id"] = fact["id"]
    report["pointers"] = pointers
    report["total"] = page["total"]
    if source.get("truncated") is not False:
        return report | {"status": "partial", "reason": "search_coverage_incomplete"}
    if not pointers:
        return report | {
            "status": "absent",
            "reason": "no_exact_refseq_cross_reference",
        }
    if len(pointers) != 1:
        return report | {
            "status": "ambiguous",
            "reason": "multiple_refseq_cross_references",
        }
    pointer = pointers[0]
    target = pointer["uniprot_accession"]
    if pointer["isoform_scoped"]:
        return report | {
            "status": "unavailable",
            "reason": "isoform_specific_cross_reference",
        }
    if not pointer["alphafold_ids"]:
        return report | {"status": "absent", "reason": "no_alphafolddb_cross_reference"}
    if pointer["alphafold_ids"] != [target]:
        return report | {"status": "ambiguous", "reason": "alphafolddb_target_mismatch"}
    try:
        candidates = alphafold.get_prediction_candidates(
            target, include_complexes=True, client=alphafold_client
        )
    except (ConnectorError, RecordNotFoundError) as error:
        failure = _failure(error)
        return report | failure | {"model_status": failure["status"]}
    models = candidates["models"]
    report["complexes_status"] = candidates["complexes_status"]
    status = "acquired" if models else "absent"
    for model in models:
        if (
            model["version"] is None
            or model["chain_occurrences_status"] == "conflicting"
            or not any(row["accession"] == target for row in model["chain_occurrences"])
        ):
            report.setdefault("unresolved_models", []).append(model)
            status = "partial"
            continue
        if model["chain_occurrences_status"] != "acquired":
            status = "partial"
        report["models"].append(model)
    return report | {"status": status, "model_status": status}


@capture_acquisitions
def structure_references(card, mmdb_client, uniprot_client, alphafold_client):
    accession, support = _anchor(card)
    report = {
        "rule": "refseq_structure_references@1",
        "card_ref": card.pinned_ref(),
        "accession": accession,
        "accession_source_assertion_id": support,
    }
    with _archive.collecting() as records:
        report["experimental"] = _experimental(accession, mmdb_client)
        report["predicted"] = _predicted(accession, uniprot_client, alphafold_client)
    if _archive.active() is not None:
        report["retrievals"] = _archive.manifest(_archive.active(), records)
    return report
