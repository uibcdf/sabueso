"""Validate Card and detached source support before comparing deposited chains."""

import re
from copy import deepcopy
from hashlib import sha256

from sabueso.mappings import mmdb

from .errors import ArgumentError, ConnectorError
from .refseq_structures import _anchor
from .source_assertion_store import generate_source_assertion_id


def _supported(fact, source, accession, subject, path, value):
    return (
        fact.get("id") == generate_source_assertion_id(source, accession, path, value)
        and fact.get("field_path") == path
        and fact.get("asserted_value") == value
        and fact.get("subject_ref") == subject
        and fact.get("source", {}).get("name") == source
        and fact.get("source", {}).get("record_id") == accession
    )


def _mmdb_link(card, tile, report, accession, assertion_id):
    """Follow the two cited statements. A report entry alone cannot prove a link."""
    if not isinstance(report, dict) or (
        report.get("rule") != "refseq_structure_references@1"
        or report.get("accession") != accession
        or report.get("card_ref") != card.pinned_ref()
        or report.get("accession_source_assertion_id") != assertion_id
    ):
        raise ArgumentError(
            "Supply the structural references of this exact RefSeq Card."
        )
    try:
        exp = report["experimental"]
        rows = [row for row in exp["entries"] if row["entry_ref"] == tile.subject_ref]
        if (
            exp["scope"] != "protein_structure"
            or exp["status"] not in ("acquired", "partial")
            or len(rows) != 1
        ):
            raise ArgumentError("Expected one supported MMDB link to this entry.")
        row = rows[0]
        uid = row["mmdb_id"]
        first, second = row["source_assertion_ids"]
        facts = exp["source_assertions"]
        (link,) = [fact for fact in facts if fact["id"] == first]
        (summary,) = [fact for fact in facts if fact["id"] == second]
        linkset = link["asserted_value"]
        value = summary["asserted_value"]
        ids = mmdb.link_ids(
            {"header": {"type": "elink"}, "linksets": [linkset]}, accession
        )
        if (
            uid not in ids
            or ids != exp["mmdb_ids"]
            or uid not in exp["summaries"]["uids"]
            or exp["summaries"]["uids"] != ids[: mmdb.BATCH_SIZE]
            or not _supported(
                link,
                mmdb.SOURCE,
                accession,
                f"refseq:{accession}",
                "mmdb.protein_structure",
                linkset,
            )
            or not _supported(
                summary, mmdb.SOURCE, uid, f"mmdb:{uid}", "mmdb.pdbacc", value
            )
            or f"pdb:{value.upper()}" != tile.subject_ref
            or link["source_metadata"]["query"]
            != {"accession": accession, "linkname": "protein_structure"}
            or link["source_metadata"]["record_path"] != ["linksets", 0]
            or any(
                not re.fullmatch(
                    "[0-9a-f]{64}", fact["source_metadata"]["record_sha256"]
                )
                for fact in (link, summary)
            )
            or summary["source_metadata"]["query"]["uids"] != exp["summaries"]["uids"]
            or summary["source_metadata"]["record_path"] != ["result", uid, "pdbacc"]
        ):
            raise ArgumentError("The cited MMDB statements disagree with the entry.")
    except (KeyError, TypeError, ValueError, AttributeError, ConnectorError) as exc:
        raise ArgumentError("Invalid MMDB structure link support.") from exc
    return deepcopy({"entry": row, "source_assertions": [link, summary]})


def _uniprot_link(card, tile, accession):
    subject = f"uniprot:{accession}"
    rows = [
        row
        for row in card.relationships("has_structure")
        if row["subject_ref"] == subject and row["object_ref"] == tile.subject_ref
    ]
    facts = []
    for row in rows:
        for key in row["source_assertion_ids"]:
            fact = card.source_assertion_store.get(key) or {}
            value = fact.get("asserted_value")
            if (
                isinstance(value, dict)
                and value.get("object_ref") == tile.subject_ref
                and _supported(
                    fact,
                    "UniProt",
                    accession,
                    subject,
                    "relationships.has_structure",
                    value,
                )
            ):
                facts.append(fact)
    if not facts:
        raise ArgumentError("Expected an explicit UniProt reference to this PDB entry.")
    return deepcopy(
        {"relationship_ids": [row["id"] for row in rows], "source_assertions": facts}
    )


def reference(card, tile, report):
    """Keep one verified, versioned source for the Card sequence and its identity."""
    refseq = (card.id or "").startswith("sabueso:protein:refseq:")
    if refseq:
        accession, assertion_id = _anchor(card)
        namespace, source = "refseq", "NCBI RefSeq"
        link = _mmdb_link(card, tile, report, accession, assertion_id)
        context = card.quality.get("refseq_pdb_context")
        if context and (
            context["entry_ref"] != tile.pinned_ref()
            or context["entry_revision"] != tile.revision
        ):
            raise ArgumentError(
                "This RefSeq context belongs to a different entry capture."
            )
    elif (card.id or "").startswith("sabueso:protein:uniprot:") and report is None:
        accession = card.id.removeprefix("sabueso:protein:uniprot:")
        namespace, source = "uniprot", "UniProt"
        link = _uniprot_link(card, tile, accession)
    else:
        raise ArgumentError("Expected an exact UniProt or RefSeq protein Card.")
    subject = f"{namespace}:{accession}"
    facts = []

    def field(path):
        node = card.get(path) or {}
        value = node.get("value")
        if value is None:
            return None
        matches = [
            fact
            for key in node.get("source_assertion_ids", ())
            if (fact := card.source_assertion_store.get(key))
            and key == fact["id"]
            and _supported(fact, source, accession, subject, path, value)
        ]
        if len(matches) != 1:
            raise ArgumentError(f"Unverified source for {path}.")
        facts.append(matches[0])
        return value

    if field("identifiers." + namespace) != accession:
        raise ArgumentError("The Card accession disagrees with its source.")
    sequence = field("sequence.primary")
    if (
        not isinstance(sequence, str)
        or not sequence
        or sequence != card.get(canonical_sequence=True)
    ):
        raise ArgumentError("Expected one verified Card sequence.")
    version = facts[-1].get("source_metadata", {}).get("sequence_version")
    if refseq and version != int(accession.split(".")[-1]):
        raise ArgumentError("The sequence version differs from the RefSeq accession.")
    result = {
        "subject_ref": subject,
        "namespace": namespace,
        "accession": accession,
        "sequence_version": version,
        "length": len(sequence),
        "sequence_sha256": sha256(sequence.encode()).hexdigest(),
    }
    if refseq:
        result["taxon_id"] = field("annotations.taxon_id")
        result["loci"] = [
            item["name"]
            for item in field("names.gene_names") or []
            if item["kind"] == "ordered_locus"
        ]
        hashes = {
            fact.get("source_metadata", {}).get("record_sha256") for fact in facts
        }
        if len(hashes) != 1 or not re.fullmatch(
            "[0-9a-f]{64}", next(iter(hashes)) or ""
        ):
            raise ArgumentError("RefSeq fields belong to different captures.")
    return {**result, "source_assertions": deepcopy(facts)}, sequence, link
