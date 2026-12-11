"""Compare deposited construct declarations with an exact RefSeq Card."""

import re

from sabueso.core.errors import ArgumentError, ConnectorError, RecordNotFoundError
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.core.tile import Tile

RULE = "pdb_refseq_construct_comparison@1"
_AXIS = ("seq_align_beg", "seq_align_end")


def _protein_source(rows, entity, taxon, locus):
    sources = [(i, row) for i, row in enumerate(rows) if row.get("entity_id") == entity]
    if len(sources) == 1:
        index, row = sources[0]
        if (
            row.get("pdbx_gene_src_ncbi_taxonomy_id") == str(taxon)
            and row.get("pdbx_gene_src_gene") in locus
        ):
            return index, row
    return None


def _comparison(alignment, polymer, sequence):
    left, right = (alignment.get(k) for k in _AXIS)
    construct = polymer.get("pdbx_seq_one_letter_code_can")
    if (
        not isinstance(construct, str)
        or any(
            not isinstance(n, str) or not re.fullmatch(r"[1-9][0-9]{0,8}", n)
            for n in (left, right)
        )
        or any(
            alignment.get(f"pdbx_{k}_ins_code") not in (None, "", ".", "?")
            for k in _AXIS
        )
    ):
        return "unavailable", None
    start, end = int(left), int(right)
    construct = "".join(construct.split())
    if not re.fullmatch(r"[A-Z]+", construct) or not 1 <= start <= end <= len(
        construct
    ):
        return "unavailable", None
    status = (
        "exact_full_reference"
        if construct[start - 1 : end] == sequence
        else "different"
    )
    return status, [start, end]


def _history(card, accession, client):
    from sabueso.tools.db.uniprot import get_entry

    try:
        source = get_entry(accession, client=client)
    except (RecordNotFoundError, ConnectorError) as exc:
        return {"accession": accession, "status": "unavailable", "reason": str(exc)}
    raw = source["record"]
    state = raw.get("entryType")
    reason = raw.get("inactiveReason") or {}
    fact = make_source_assertion(
        "uniprot.entry_lifecycle",
        raw,
        "UniProt",
        accession,
        source["retrieved_at"],
        subject_ref=f"uniprot:{accession}",
    )
    fact["source_metadata"] = {
        "url": f"https://rest.uniprot.org/uniprotkb/{accession}.json",
    }
    assertion = card.source_assertion_store.add(fact)
    return {
        "accession": accession,
        "status": "inactive"
        if state == "Inactive" and raw.get("primaryAccession") == accession
        else "unverified_lifecycle",
        "reason": reason.get("inactiveReasonType")
        if isinstance(reason, dict)
        else None,
        "declared_successors": reason.get("mergeDemergeTo", [])
        if isinstance(reason, dict)
        else [],
        "source_assertion_id": assertion,
    }


def add_pdb_context(card, tile, uniprot_client):
    from sabueso.resolver.entity_resolver import UNIPROT_ACCESSION

    if not isinstance(tile, Tile) or tile.kind != "pdb_entry":
        raise ArgumentError("Pass a captured PDB entry Tile.", argument="pdb_entry")
    entry = tile.source_entry()
    # This view describes the archived construct inventory on the entry's native axes.
    report = {
        "rule": RULE,
        "entry_ref": tile.pinned_ref(),
        "entry_revision": tile.revision,
        "status": "unavailable",
        "sequence_axis": "deposited_construct",
        "coordinate_status": "not_queried",
        "comparisons": [],
        "historical_uniprot": [],
    }
    card.quality["refseq_pdb_context"] = report
    inventory = entry.inventory
    _, *headers = entry.sources
    if len(headers) != 1 or inventory["status"] != "complete":
        report["reason"] = inventory["reason"]
        return
    header = headers[0]
    categories = header["record"]["categories"]
    keys = ("names.gene_names", "annotations.taxon_id", "sequence.primary")
    fields = [card.get(key) or {} for key in keys]
    loci, taxon, sequence = [field.get("value") for field in fields]
    if not all((loci, taxon, sequence)):
        report["reason"] = "refseq_reference_fields_unavailable"
        return
    locus = {row["name"] for row in loci if row["kind"] == "ordered_locus"}
    support = [ref for field in fields for ref in field["source_assertion_ids"]]
    entity_rows = {row["entity_id"]: row for row in inventory["entities"]}
    src_rows = categories.get("entity_src_gen", ())
    polymers = {
        row["entity_id"]: (i, row)
        for i, row in enumerate(categories.get("entity_poly", ()))
    }
    refs = {
        row["id"]: (i, row) for i, row in enumerate(categories.get("struct_ref", ()))
    }

    def assertion(category, index, row):
        fact = make_source_assertion(
            "pdb_entry.refseq_context." + category,
            row,
            "RCSB PDB",
            entry.accession,
            header["retrieved_at"],
            subject_ref=tile.subject_ref,
        )
        fact["source_metadata"] = {
            "record_path": [category, index],
            "record_sha256": header["record"]["sha256"],
            "entry_revision": tile.revision,
        }
        return card.source_assertion_store.add(fact)

    historical = {}
    for index, alignment in enumerate(categories.get("struct_ref_seq", ())):
        ref = refs.get(alignment.get("ref_id"))
        if ref is None or ref[1].get("db_name") != "UNP":
            continue
        entity = ref[1].get("entity_id")
        accession = ref[1].get("pdbx_db_accession")
        organism = _protein_source(src_rows, entity, taxon, locus)
        author = alignment.get("pdbx_strand_id")
        if (
            not organism
            or entity not in polymers
            or entity not in entity_rows
            or not isinstance(accession, str)
            or not UNIPROT_ACCESSION.fullmatch(accession)
            or accession != alignment.get("pdbx_db_accession")
            or alignment.get("pdbx_PDB_id_code") != entry.accession
        ):
            continue
        labels = [
            row["asym_id"]
            for row in entity_rows[entity]["instances"]
            if author in row["auth_asym_ids"]
        ]
        if len(labels) != 1:
            continue
        polymer = polymers[entity]
        status, interval = _comparison(alignment, polymer[1], sequence)
        report["comparisons"].append(
            {
                "entity_id": entity,
                "label_asym_id": labels[0],
                "auth_asym_id": author,
                "construct_range": interval,
                "status": status,
                "historical_uniprot_accession": accession,
                "source_assertion_ids": [
                    *support,
                    assertion("entity_src_gen", *organism),
                    assertion("entity_poly", *polymer),
                    assertion("struct_ref", *ref),
                    assertion("struct_ref_seq", index, alignment),
                ],
            }
        )
        if accession not in historical:
            historical[accession] = _history(card, accession, uniprot_client)
    report["historical_uniprot"] = list(historical.values())
    report["status"] = "acquired" if report["comparisons"] else "not_stated"
