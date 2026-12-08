"""Native BRENDA EC-class descriptions, without protein activity transfer."""

from __future__ import annotations

import re
from copy import deepcopy

from sabueso.core.errors import ConnectorError, StorageError
from sabueso.core.snapshot import canonical_json, digest
from sabueso.core.source_assertion_store import make_source_assertion

URL = "https://sparql.dsmz.de/api/brenda"
EC_ROOT = "https://purl.dsmz.de/brenda/ec/"
FIELDS = ("ec", "label", "name", "description")
PREFIXES = (
    "PREFIX d3o: <https://purl.dsmz.de/schema/> "
    "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#> "
    "PREFIX dcterms: <http://purl.org/dc/terms/> "
)
STRING = "http://www.w3.org/2001/XMLSchema#string"
LANG_STRING = "http://www.w3.org/1999/02/22-rdf-syntax-ns#langString"
SYNONYM_FORMAT = "sabueso.brenda_synonym_index@1"
SYNONYM_RULE = "brenda_protein_synonym@1"
UNIPROT_SOURCES = frozenset({"uniprot", "swissprot", "trembl"})


def synonym_key(name):
    return name.strip().casefold()


def synonym_rows(entries):
    """Join synonym rows to their own native protein and reference records."""
    for ec, entry in entries.items():
        for index, row in enumerate(entry.get("synonyms", ())):
            if not isinstance(row.get("value"), str) or not synonym_key(row["value"]):
                raise StorageError(f"Missing BRENDA synonym literal at {ec}:{index}.")
            yield {
                "ec": ec,
                "locator": f"/data/{ec}/synonyms/{index}",
                "synonym": row,
                "proteins": {
                    key: entry.get("protein", {}).get(key)
                    for key in row.get("proteins", ())
                },
                "references": {
                    key: entry.get("reference", {}).get(key)
                    for key in row.get("references", ())
                },
            }


def _valid_synonym_links(records, ids):
    return (
        isinstance(ids, (list, tuple))
        and all(isinstance(key, str) for key in ids)
        and isinstance(records, dict)
        and records.keys() == set(ids)
        and all(
            record is None or (isinstance(record, dict) and record.get("id") == key)
            for key, record in records.items()
        )
    )


def validate_synonyms(result, name):
    """Require a complete exact-name response bound to a supplied source capture."""
    if not isinstance(result, dict):
        raise ConnectorError("Expected a BRENDA synonym response.")
    receipt = result.get("snapshot_receipt")
    rows = result.get("record")
    if (
        result.get("source") != "BRENDA"
        or result.get("kind") != "synonyms"
        or result.get("query") != {"name": name}
        or result.get("truncated") is not False
        or not isinstance(receipt, dict)
        or receipt.get("format") != SYNONYM_FORMAT
        or not re.fullmatch(r"20\d{2}\.[12]", str(receipt.get("release", "")))
        or result.get("version") != receipt["release"]
        or not re.fullmatch(r"[0-9a-f]{64}", str(receipt.get("input_sha256", "")))
        or not isinstance(rows, list)
    ):
        raise ConnectorError("Expected a complete versioned BRENDA synonym response.")
    for row in rows:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("ec"), str)
            or not isinstance(row.get("locator"), str)
            or not isinstance(row.get("synonym"), dict)
            or not isinstance(row["synonym"].get("value"), str)
            or synonym_key(row["synonym"]["value"]) != synonym_key(name)
            or not _valid_synonym_links(
                row.get("proteins"), row["synonym"].get("proteins", ())
            )
            or not _valid_synonym_links(
                row.get("references"), row["synonym"].get("references", ())
            )
        ):
            raise ConnectorError(
                "The BRENDA synonym rows differ from the requested scope."
            )


def synonym_support(rows, organism):
    """Separate linked accessions and unresolved records within an exact scope."""
    from sabueso.resolver.entity_resolver import UNIPROT_ACCESSION

    matches, unresolved = {}, []
    for row in rows:
        for protein_id, protein in (row["proteins"] or {None: None}).items():
            protein = protein or {}
            native_organism = protein.get("organism")
            if (
                organism is not None
                and native_organism
                and synonym_key(native_organism) != synonym_key(organism)
            ):
                continue
            linked = {
                acc
                for acc in protein.get("accessions", ())
                if protein.get("source") in UNIPROT_SOURCES
                and UNIPROT_ACCESSION.fullmatch(acc)
            }
            if linked and (organism is None or native_organism):
                for accession in sorted(linked):
                    matches.setdefault(accession, []).append((row, protein_id))
            else:
                unresolved.append(
                    {
                        "locator": row["locator"],
                        "protein_id": protein_id,
                        "organism": native_organism,
                    }
                )
    return matches, unresolved


def map_protein_synonym(result, accession, row, protein_id):
    """Capture the original BRENDA assertion supporting the stated accession."""
    version = result["version"]
    assertion = make_source_assertion(
        "identifiers.uniprot",
        accession,
        "BRENDA",
        f"{version}:{row['locator']}:{protein_id}:{accession}",
        result.get("retrieved_at"),
        subject_ref=f"uniprot:{accession}",
    )
    assertion["source"]["version"] = version
    assertion["source_metadata"] = {
        "native_row": deepcopy(row),
        "protein_id": protein_id,
        "snapshot_receipt": deepcopy(result["snapshot_receipt"]),
    }
    return assertion


def response_query(identifier):
    """Bind one exact numeric EC literal; no wildcard or protein accession."""
    if not isinstance(identifier, str) or not re.fullmatch(
        r"[1-9][0-9]*(?:\.(?:0|[1-9][0-9]*)){3}", identifier
    ):
        raise ConnectorError(
            "BRENDA requires an exact four-component numeric EC number."
        )
    sparql = (
        PREFIXES
        + "SELECT ?ec ?label ?name ?description WHERE { VALUES ?ec { <"
        + EC_ROOT
        + identifier
        + "> } ?ec a d3o:ECNumber ; rdfs:label ?label . "
        + "OPTIONAL { ?ec d3o:hasSystematicName ?name . } "
        + "OPTIONAL { ?ec dcterms:description ?description . } }"
    )
    return {"ec": identifier, "fields": list(FIELDS), "sparql": sparql}


def _literal(node):
    if (
        not isinstance(node, dict)
        or not {"type", "value"}
        <= set(node)
        <= {"type", "value", "datatype", "xml:lang"}
        or node["type"] not in ("literal", "typed-literal")
        or not isinstance(node["value"], str)
        or ("datatype" in node and node["datatype"] not in (STRING, LANG_STRING))
        or (node["type"] == "typed-literal" and "datatype" not in node)
        or (
            "xml:lang" in node
            and (
                not isinstance(node["xml:lang"], str)
                or not node["xml:lang"]
                or node.get("datatype", LANG_STRING) != LANG_STRING
            )
        )
        or (node.get("datatype") == LANG_STRING and "xml:lang" not in node)
    ):
        raise ConnectorError(
            "BRENDA selected descriptions require native RDF string terms."
        )


def validate_enzyme_class(payload, identifier):
    """Validate every solution; preserve missing OPTIONALs and empty literals."""
    response_query(identifier)
    try:
        canonical_json(payload)
    except (StorageError, ValueError, TypeError) as error:
        raise ConnectorError("BRENDA requires finite native JSON.") from error
    if (
        not isinstance(payload, dict)
        or set(payload) != {"head", "results"}
        or not isinstance(payload["head"], dict)
        or not {"vars"} <= set(payload["head"]) <= {"vars", "link"}
        or payload["head"]["vars"] != list(FIELDS)
        or (
            "link" in payload["head"]
            and (
                not isinstance(payload["head"]["link"], list)
                or any(not isinstance(v, str) for v in payload["head"]["link"])
            )
        )
        or not isinstance(payload["results"], dict)
        or set(payload["results"]) != {"bindings"}
        or not isinstance(payload["results"]["bindings"], list)
    ):
        raise ConnectorError(
            "Unsupported BRENDA SPARQL results, fields or cut metadata."
        )
    rows = payload["results"]["bindings"]
    for row in rows:
        if (
            not isinstance(row, dict)
            or not {"ec", "label"} <= set(row) <= set(FIELDS)
            or row["ec"] != {"type": "uri", "value": EC_ROOT + identifier}
        ):
            raise ConnectorError(
                "BRENDA native EC identity or binding scope differs from query."
            )
        for field in set(row) - {"ec"}:
            _literal(row[field])
    return rows


def map_enzyme_class(envelope):
    """Record source class descriptions on their own EC subject, retaining RDF terms."""
    if (
        not isinstance(envelope, dict)
        or envelope.get("source") != "BRENDA"
        or envelope.get("kind") != "enzyme_class"
        or envelope.get("version") is not None
        or envelope.get("truncated") is not False
        or not isinstance(envelope.get("query"), dict)
    ):
        raise ConnectorError("BRENDA requires the qualified EC-class envelope.")
    query = envelope["query"]
    if query != response_query(query.get("ec")):
        raise ConnectorError("Unsupported BRENDA query or selected fields.")
    rows = validate_enzyme_class(envelope.get("record"), query["ec"])
    response_hash = digest(canonical_json(envelope["record"]))
    assertions = []
    for index, row in enumerate(rows):
        assertion = make_source_assertion(
            "annotations.enzyme_class_context",
            deepcopy(row),
            "BRENDA",
            f"{query['ec']}:{response_hash}:{index}",
            envelope.get("retrieved_at"),
            subject_ref=f"brenda:ec:{query['ec']}",
        )
        assertion["source"]["version"] = None
        assertion["source_metadata"] = {
            "native_response": deepcopy(envelope["record"]),
            "binding_index": index,
            "response_hash": response_hash,
            "query": deepcopy(query),
            "mapping_scope": {
                "identity": "native_EC_URI; no_protein_organism_or_similarity_identity_transfer",
                "classification": "source_EC_class_record; no_Sabueso_derived_assignment",
                "revision": "prototype_dataset_and_individual_class_revisions_not_stated",
                "coverage": "all_received_solutions_for_fixed_four_fields; no_database_completeness_claim",
                "kinetics": "unqueried; no_kinetic_constants_inhibitors_cofactors_or_activity_claim",
            },
        }
        if "snapshot_receipt" in envelope:
            assertion["source_metadata"]["snapshot_receipt"] = deepcopy(
                envelope["snapshot_receipt"]
            )
        assertions.append(assertion)
    return assertions
