"""Trace the PDB component inventory separately from ligand-to-site matches."""

from collections import defaultdict

from .ligand_report import _original

RULE = "pdb_ligand_inventory@1"
PATH = "relationships.has_structure"


def _components(raw):
    # Only this input distinguishes GraphQL null from [] and an older
    # projection which did not preserve the field.
    inputs = raw.get("ligand_investigation_inputs")
    if not isinstance(inputs, dict) or "nonpolymer_entities" not in inputs:
        return "not_retained", []
    entities = inputs["nonpolymer_entities"]
    if entities is None:
        return "stated_null", []
    if not isinstance(entities, list):
        return "unverified", []
    codes = set()
    for entity in entities:
        ids = (
            entity.get("rcsb_nonpolymer_entity_container_identifiers")
            if isinstance(entity, dict)
            else None
        )
        code = ids.get("nonpolymer_comp_id") if isinstance(ids, dict) else None
        if not isinstance(code, str) or not code.strip():
            return "unverified", []
        codes.add(code)
    return ("reported" if codes else "empty"), sorted(codes)


def inventory(card):
    """Read only original UniProt associations for this exact protein."""
    subject = card.id.removeprefix("sabueso:protein:")
    if not subject.startswith("uniprot:"):
        return None
    requested = defaultdict(set)
    for row in card.quality.get("enrichments", []):
        if row.get("source") == "RCSB PDB" and row.get("structure"):
            requested[row["structure"]].add(row["status"])
    entries = []
    for rel in card.relationships("has_structure"):
        ref = rel["object_ref"]
        if rel["subject_ref"] != subject or not ref.startswith("pdb:"):
            continue
        code = ref.removeprefix("pdb:")
        links, records = [], []
        invalid = False
        for key in dict.fromkeys(rel["source_assertion_ids"]):
            fact = _original(card, key, PATH)
            if not fact or fact["asserted_value"].get("object_ref") != ref:
                invalid = True
                continue
            source = fact["source"]
            if source["name"] == "UniProt":
                if (
                    fact.get("subject_ref")
                    == subject
                    == "uniprot:" + str(source.get("record_id"))
                ):
                    links.append(key)
                else:
                    invalid = True
            elif source["name"] == "RCSB PDB":
                if (
                    source.get("record_id") == code
                    and fact.get("subject_ref") == ref
                    and fact["asserted_value"].get("subject_ref") == subject
                ):
                    records.append(fact)
                else:
                    invalid = True
        if not links:
            continue
        outcomes = requested[code]
        request = (
            next(iter(outcomes))
            if len(outcomes) == 1
            else "mixed"
            if outcomes
            else None
        )
        codes = []
        if invalid or len(records) > 1:
            status = "unverified"
        elif records:
            status, codes = _components(records[0]["asserted_value"])
        elif request is None:
            status = "not_requested"
        else:
            status = "unavailable"
        entries.append(
            {
                "pdb_id": code,
                "request_status": request,
                "component_status": status,
                "component_ids": codes,
                "source_assertion_ids": [*links, *(fact["id"] for fact in records)],
            }
        )
    return (
        {"rule": RULE, "entries": sorted(entries, key=lambda row: row["pdb_id"])}
        if entries
        else None
    )
