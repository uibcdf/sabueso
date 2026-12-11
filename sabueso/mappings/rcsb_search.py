"""Read search occurrences separately from the PDB records they name."""

from __future__ import annotations

import re
from copy import deepcopy
from dataclasses import asdict
from hashlib import sha256

from sabueso.core.errors import ConnectorError, StorageError
from sabueso.core.snapshot import canonical_json, digest
from sabueso.core.source_assertion_store import make_source_assertion

SOURCE = "RCSB PDB"
RULE = "rcsb_protein_sequence_hits@1"
ENTITY = re.compile(r"([0-9][A-Za-z0-9]{3})_([1-9][0-9]*)")


def protein_input(value):
    """Read a single sequence locally. No lookup, missing-value fill or identity inference."""
    from sabueso.core.card import Card
    from sabueso.mappings.refseq import EXACT
    from sabueso.resolver.entity_resolver import UNIPROT_ACCESSION

    context = {"namespace": "protein_sequence"}
    if isinstance(value, Card):
        parts = (value.id or "").split(":")
        if (
            len(parts) != 4
            or parts[:2] != ["sabueso", "protein"]
            or not (
                (parts[2] == "uniprot" and UNIPROT_ACCESSION.fullmatch(parts[3]))
                or (parts[2] == "refseq" and EXACT.fullmatch(parts[3]))
            )
        ):
            return None, context, "exact_protein_card_required"
        context.update(
            namespace=parts[2], accession=parts[3], card_ref=value.pinned_ref()
        )
        reference = value.get(canonical_sequence=True, output="both")
        if reference.status != "known" or not reference.sources:
            return None, context, "canonical_sequence_unavailable"
        expected_source = {"uniprot": "UniProt", "refseq": "NCBI RefSeq"}[parts[2]]
        if not any(
            citation.name == expected_source
            and citation.record_id == parts[3]
            and (claim := value.source_assertion_store.get(citation.assertion_id))
            and claim.get("subject_ref") == f"{parts[2]}:{parts[3]}"
            and claim.get("field_path") == "sequence.primary"
            and claim.get("asserted_value") == reference.value
            for citation in reference.sources
        ):
            return None, context, "canonical_sequence_unverified"
        context["sources"] = [asdict(source) for source in reference.sources]
        value = reference.value
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z]+", value.strip()):
        return None, context, "single_raw_protein_sequence_required"
    sequence = value.strip().upper()
    context.update(
        sequence_sha256=sha256(sequence.encode("ascii")).hexdigest(),
        length=len(sequence),
    )
    if len(sequence) < 25:
        return None, context, "sequence_shorter_than_25"
    return sequence, context, None


def _alignments(row):
    """Retain all native contexts and node scores, including unstated data."""
    alignments = []
    services = row.get("services")
    if services is not None and not isinstance(services, list):
        raise ConnectorError("Malformed RCSB search services.")
    for service in services or []:
        if not isinstance(service, dict):
            raise ConnectorError("Malformed RCSB search service.")
        nodes = service.get("nodes")
        if nodes is not None and not isinstance(nodes, list):
            raise ConnectorError("Malformed RCSB search nodes.")
        for node in nodes or []:
            if not isinstance(node, dict):
                raise ConnectorError("Malformed RCSB search node.")
            contexts = node.get("match_context")
            if contexts is not None and (
                not isinstance(contexts, list)
                or not all(isinstance(v, dict) for v in contexts)
            ):
                raise ConnectorError("Malformed RCSB match context.")
            alignments.append(
                {
                    "service_type": service.get("service_type"),
                    "node_id": node.get("node_id"),
                    "original_score": node.get("original_score"),
                    "norm_score": node.get("norm_score"),
                    "match_context": deepcopy(contexts),
                }
            )
    return alignments


def page_hits(page):
    """Keep every returned occurrence with a pointer to its page and native path."""
    payload = page["record"]
    if page["http_status"] == 204:
        if payload is None:
            return 0, []
        raise ConnectorError("RCSB HTTP 204 cannot contain a page.")
    if not isinstance(payload, dict):
        raise ConnectorError("RCSB sequence search requires a native page.")
    total = payload.get("total_count")
    rows = payload.get("result_set", [] if total == 0 else None)
    query = page["query"]
    if (
        type(total) is not int
        or total < 0
        or not isinstance(rows, list)
        or len(rows) > query["rows"]
        or len(rows) + query["start"] > total
    ):
        raise ConnectorError("Invalid RCSB search count or page size.")
    try:
        page_hash = digest(canonical_json(payload))
        request_hash = digest(canonical_json(query))
    except (StorageError, TypeError, ValueError) as exc:
        raise ConnectorError("Invalid RCSB search JSON.") from exc
    hits = []
    for i, row in enumerate(rows):
        identifier = row.get("identifier") if isinstance(row, dict) else None
        match = ENTITY.fullmatch(identifier) if isinstance(identifier, str) else None
        if not match:
            raise ConnectorError("Expected a classic PDB polymer entity identifier.")
        entry, entity = match.groups()
        assertion = make_source_assertion(
            "search.polymer_entity",
            deepcopy(row),
            SOURCE,
            f"{request_hash}:{page_hash}:result_set:{i}",
            page["retrieved_at"],
            subject_ref=f"rcsb_search:{request_hash}",
        )
        assertion["source_metadata"] = {
            "query": deepcopy(query),
            "response_hash": page_hash,
            "locator": ["result_set", i],
        }
        hit = {
            "rule": RULE,
            "identifier": identifier,
            "structure_ref": f"pdb:{entry.upper()}",
            "entity_id": entity,
            "index": query["start"] + i,
            "sequence_sha256": query["sequence_sha256"],
            "score": row.get("score"),
            "alignments": _alignments(row),
            "assertion": assertion,
        }
        hit["pin"] = digest(canonical_json(hit))
        hits.append(hit)
    return total, hits


def valid_hit(hit):
    if not isinstance(hit, dict) or hit.get("rule") != RULE:
        return False
    try:
        match = ENTITY.fullmatch(hit["identifier"])
        return bool(
            match
            and hit["structure_ref"] == f"pdb:{match[1].upper()}"
            and hit["entity_id"] == match[2]
            and hit["assertion"]["asserted_value"]["identifier"] == hit["identifier"]
            and hit["pin"]
            == digest(canonical_json({k: v for k, v in hit.items() if k != "pin"}))
        )
    except (KeyError, TypeError, StorageError):
        return False
