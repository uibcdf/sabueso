"""Build a protein Card anchored to one exact RefSeq accession version."""

from sabueso.core.aggregator import build_card_from_mapping
from sabueso.core.errors import ConnectorError
from sabueso.core.source_acquisition import capture_acquisitions
from sabueso.mappings.refseq import map_protein
from sabueso.resolver.entity_resolver import EntityResolution
from sabueso.tools.db.refseq import exact_accession, get_protein

RULE = "refseq_accession_version@1"


@capture_acquisitions
def resolve_protein_card(
    identifier, *, refseq_client=None, pdb_entry=None, uniprot_client=None
):
    accession = exact_accession(identifier)
    subject = f"refseq:{accession}"
    decision = {"query": subject, "rules": [RULE]}
    try:
        source = get_protein(accession, client=refseq_client)
    except ConnectorError as exc:
        decision.update(record_status="retrieval_failed", source_error=str(exc))
        return None, EntityResolution("error", decision=decision)
    record = source["record"]
    decision["record_status"] = record["status"]
    if record["status"] != "recorded":
        decision["record"] = record
        alternatives = (
            [
                {
                    "entity_ref": f"refseq:{record['accession']}",
                    "basis": "returned_version",
                }
            ]
            if record.get("accession") and record["accession"] != accession
            else []
        )
        return None, EntityResolution(
            "not_found", alternatives=alternatives, decision=decision
        )
    mapping = map_protein(source)
    card = build_card_from_mapping(
        mapping, meta={"entity_type": "protein"}, entity_subjects={subject}
    )
    if pdb_entry is not None:
        from sabueso.core.refseq_pdb import add_pdb_context

        add_pdb_context(card, pdb_entry, uniprot_client)
    return card, EntityResolution("resolved", entity_ref=subject, decision=decision)
