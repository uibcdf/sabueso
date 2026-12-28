"""BRENDA class descriptions, synonyms, enzyme roles and compound structures."""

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


def _sparql_rows(payload, fields):
    try:
        canonical_json(payload)
    except (StorageError, ValueError, TypeError) as error:
        raise ConnectorError("BRENDA requires finite native JSON.") from error
    if (
        not isinstance(payload, dict)
        or set(payload) != {"head", "results"}
        or not isinstance(payload["head"], dict)
        or not {"vars"} <= set(payload["head"]) <= {"vars", "link"}
        or payload["head"]["vars"] != list(fields)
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
    return payload["results"]["bindings"]


def validate_enzyme_class(payload, identifier):
    """Validate every solution; preserve missing OPTIONALs and empty literals."""
    response_query(identifier)
    rows = _sparql_rows(payload, FIELDS)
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


MODULATOR_FIELD = "annotations.enzyme_modulators"
MODULATOR_FIELDS = (
    "accession",
    "enzyme",
    "effect",
    "role",
    "compound",
    "label",
    "reference",
    "pmid",
)
MODULATOR_LIMIT = 1000
_SCHEMA = "https://purl.dsmz.de/schema/"
_UNIPROT = "http://purl.uniprot.org/uniprot/"
_ROLES = {_SCHEMA + "inhibits": "inhibitor", _SCHEMA + "activates": "activator"}


def modulator_query(accession):
    """Query only roles linked to this accession. Intersect reference sets in RDF."""
    from sabueso.mappings.uniprot_isoforms import BASE

    if not isinstance(accession, str) or not re.fullmatch(BASE, accession):
        raise ConnectorError("BRENDA requires an exact base UniProt accession.")
    sparql = (
        "PREFIX d3o: <https://purl.dsmz.de/schema/> "
        "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#> "
        "SELECT DISTINCT ?accession ?enzyme ?effect ?role ?compound ?label ?reference ?pmid "
        f"WHERE {{ VALUES ?accession {{ <{_UNIPROT}{accession}> }} "
        "VALUES ?effect { d3o:inhibits d3o:activates } "
        "?enzyme d3o:hasIdentifier ?accession . ?role ?effect ?enzyme . "
        "OPTIONAL { ?role d3o:refersToCompound ?compound . "
        "OPTIONAL { ?compound rdfs:label ?label } } "
        "OPTIONAL { ?role d3o:hasReference ?reference . ?enzyme d3o:hasReference ?reference . "
        "OPTIONAL { ?reference d3o:hasPubMedID ?pmid } } } "
        f"ORDER BY ?enzyme ?effect ?role ?compound ?label ?reference ?pmid LIMIT {MODULATOR_LIMIT + 1}"
    )
    return {"accession": accession, "fields": list(MODULATOR_FIELDS), "sparql": sparql}


def _uri(term):
    if not (
        isinstance(term, dict)
        and set(term) == {"type", "value"}
        and term["type"] == "uri"
        and isinstance(term["value"], str)
    ):
        raise ConnectorError("Expected a BRENDA RDF resource URI.")
    return term["value"]


def _resource_id(term, kind):
    prefix = f"https://purl.dsmz.de/brenda/{kind}/"
    uri = _uri(term)
    if not uri.startswith(prefix) or not re.fullmatch(r"[0-9]+", uri[len(prefix) :]):
        raise ConnectorError(f"Expected a BRENDA {kind} resource.")
    return uri[len(prefix) :]


COMPOUND_FIELDS = ("compound", "structure", "inchi", "key")
COMPOUND_LIMIT = 100
COMPOUND_RULE = "brenda_compound_identity@1"


def compound_query(identifier):
    """Read all structure links for one native compound, including unkeyed links."""
    if not isinstance(identifier, str) or not re.fullmatch(r"[1-9][0-9]*", identifier):
        raise ConnectorError("BRENDA requires an exact numeric compound ID.")
    sparql = (
        "PREFIX d3o: <https://purl.dsmz.de/schema/> "
        "SELECT ?compound ?structure ?inchi ?key WHERE { "
        f"VALUES ?compound {{ <https://purl.dsmz.de/brenda/compound/{identifier}> }} "
        "?compound a d3o:ChemicalCompound . OPTIONAL { "
        "?compound d3o:hasStructure ?structure . "
        "OPTIONAL { ?structure d3o:hasInChI ?inchi } "
        "OPTIONAL { ?structure d3o:hasInChIKey ?key } } } "
        f"ORDER BY ?structure ?inchi ?key LIMIT {COMPOUND_LIMIT + 1}"
    )
    return {
        "compound_id": identifier,
        "fields": list(COMPOUND_FIELDS),
        "sparql": sparql,
    }


def validate_compound(payload, identifier):
    """Bind every solution, including the cut sentinel, to the requested compound."""
    compound_query(identifier)
    rows = _sparql_rows(payload, COMPOUND_FIELDS)
    if len(rows) > COMPOUND_LIMIT + 1:
        raise ConnectorError("BRENDA returned more compound solutions than requested.")
    for row in rows:
        if (
            not isinstance(row, dict)
            or not {"compound"} <= row.keys() <= set(COMPOUND_FIELDS)
            or _resource_id(row["compound"], "compound") != identifier
            or ("structure" not in row and len(row) != 1)
        ):
            raise ConnectorError(
                "BRENDA compound identity or structure scope differs from query."
            )
        if "structure" in row:
            _resource_id(row["structure"], "structure")
        for name in ("inchi", "key"):
            if name in row:
                _literal(row[name])
    return rows


def _compound_identity(rows):
    """Only a complete, single stated structure can supply a molecular anchor."""
    from sabueso.mappings.molecule_identity import STANDARD_INCHIKEY

    if not rows:
        return None, "not_found"
    if len(rows) > COMPOUND_LIMIT:
        return None, "truncated"
    structures = {row.get("structure", {}).get("value") for row in rows}
    if len(structures) != 1:
        return None, "multiple_structures"
    if None in structures:
        return None, "no_structure"
    if any("key" not in row or "inchi" not in row for row in rows):
        return None, "incomplete_descriptors"
    descriptors = {(row["inchi"]["value"], row["key"]["value"]) for row in rows}
    if len(descriptors) != 1:
        return None, "conflicting_descriptors"
    inchi, literal = descriptors.pop()
    key = literal.removeprefix("InChIKey=")
    if (
        not re.fullmatch(r"InChI=1S/\S+", inchi)
        or not literal.startswith("InChIKey=")
        or not STANDARD_INCHIKEY.fullmatch(key)
    ):
        return None, "nonstandard_descriptors"
    return key, None


def _compound_metadata(query, record):
    row = record["results"]["bindings"][0]
    return {
        "rule": COMPOUND_RULE,
        "structure_id": _resource_id(row["structure"], "structure"),
        "response_hash": digest(canonical_json(record)),
        "query": deepcopy(query),
    }


def supports_compound_identity(fact, record, anchor):
    """Recheck the native bridge on a retained Card, independent of its label."""
    source = fact["source"]
    identifier = source.get("record_id")
    value = fact["asserted_value"]
    if (
        source.get("name") != "BRENDA"
        or source.get("version") is not None
        or fact.get("subject_ref") != record
        or record != f"brenda.compound:{identifier}"
        or value.get("object_ref") != anchor
    ):
        return False
    try:
        key, _ = _compound_identity(validate_compound(value.get("record"), identifier))
    except ConnectorError:
        return False
    if key is None or anchor != f"inchikey:{key}":
        return False
    expected = _compound_metadata(compound_query(identifier), value["record"])
    metadata = fact.get("source_metadata")
    return isinstance(metadata, dict) and all(
        metadata.get(k) == v for k, v in expected.items()
    )


def map_compound_identity(envelope):
    """Project a single native structure or explain why the record stays separate."""
    from sabueso.core.relationship_store import make_relationship

    query = envelope.get("query") if isinstance(envelope, dict) else None
    if (
        not isinstance(query, dict)
        or query != compound_query(query.get("compound_id"))
        or envelope.get("source") != "BRENDA"
        or envelope.get("kind") != "compound"
        or envelope.get("version") is not None
    ):
        raise ConnectorError("Expected an exact BRENDA compound envelope.")
    identifier = query["compound_id"]
    rows = validate_compound(envelope.get("record"), identifier)
    if envelope.get("truncated") is not (len(rows) > COMPOUND_LIMIT):
        raise ConnectorError("BRENDA compound cut differs from the received solutions.")
    key, reason = _compound_identity(rows)
    if not key:
        return None, None, reason

    ref = f"brenda.compound:{identifier}"
    anchor = f"inchikey:{key}"
    metadata = _compound_metadata(query, envelope["record"])

    def assertion(path, value):
        fact = make_source_assertion(
            path,
            value,
            "BRENDA",
            identifier,
            envelope.get("retrieved_at"),
            subject_ref=ref,
        )
        fact["source"]["version"] = None
        fact["source_metadata"] = deepcopy(metadata)
        return fact

    stated = assertion(
        "relationships.same_as",
        {"object_ref": anchor, "record": deepcopy(envelope["record"])},
    )
    key_fact = assertion("identifiers.inchikey", rows[0]["key"]["value"])
    key_fact["normalized_value"] = key
    inchi = rows[0]["inchi"]["value"]
    inchi_fact = assertion("identifiers.inchi", inchi)
    return (
        {
            "fields": {"identifiers.inchikey": key, "identifiers.inchi": inchi},
            "source_assertions": [key_fact, inchi_fact, stated],
            "field_source_assertions": {
                "identifiers.inchikey": [key_fact["id"]],
                "identifiers.inchi": [inchi_fact["id"]],
            },
            "relationships": [
                make_relationship(
                    ref, "same_as", anchor, source_assertion_ids=[stated["id"]]
                )
            ],
        },
        key,
        None,
    )


def validate_modulators(payload, accession):
    """Validate all bindings including the extra row that detects a cut."""
    modulator_query(accession)
    rows = _sparql_rows(payload, MODULATOR_FIELDS)
    if len(rows) > MODULATOR_LIMIT + 1:
        raise ConnectorError("BRENDA returned more solutions than requested.")
    for row in rows:
        if (
            not isinstance(row, dict)
            or not set(MODULATOR_FIELDS[:4]) <= set(row) <= set(MODULATOR_FIELDS)
            or _uri(row["accession"]) != _UNIPROT + accession
            or _uri(row["effect"]) not in _ROLES
            or ("label" in row and "compound" not in row)
            or ("pmid" in row and "reference" not in row)
        ):
            raise ConnectorError(
                "BRENDA modulator identity, effect or scope differs from query."
            )
        _resource_id(row["enzyme"], "enzyme")
        _resource_id(row["role"], _ROLES[_uri(row["effect"])])
        for name in ("compound", "reference"):
            if name in row:
                _resource_id(row[name], name)
        for name in ("label", "pmid"):
            if name in row:
                _literal(row[name])
        if "pmid" in row and not re.fullmatch(r"[1-9][0-9]*", row["pmid"]["value"]):
            raise ConnectorError("Invalid BRENDA PubMed identifier.")
    return rows


def _role_record(rows, indices):
    row = rows[indices[0]]
    role = _ROLES[_uri(row["effect"])]
    role_id = _resource_id(row["role"], role)
    enzyme = _resource_id(row["enzyme"], "enzyme")
    label = row.get("label", {}).get("value")
    references = [
        {
            "reference_id": _resource_id(rows[i]["reference"], "reference"),
            "pubmed_id": rows[i].get("pmid", {}).get("value"),
        }
        for i in indices
        if "reference" in rows[i]
    ]
    item = {
        "enzyme_id": enzyme,
        "role_id": f"{role}/{role_id}",
        "effect": _uri(row["effect"]).removeprefix(_SCHEMA),
        "compound_id": _resource_id(row["compound"], "compound")
        if "compound" in row
        else None,
        "compound_name": label
        if label and label.strip().casefold() not in {"", "more"}
        else None,
        "shared_references": references,
    }
    return item


def matches_role(native, accession, reading):
    """Check that every original binding supports this one role and reference set."""
    payload = {"head": {"vars": list(MODULATOR_FIELDS)}, "results": native}
    rows = validate_modulators(payload, accession)
    keys = {
        canonical_json({k: row[k] for k in MODULATOR_FIELDS[:6] if k in row})
        for row in rows
    }
    return len(keys) == 1 and _role_record(rows, range(len(rows))) == reading


def map_modulators(envelope):
    """Keep the original bindings per role. Shared references have no finer scope."""
    query = envelope.get("query") if isinstance(envelope, dict) else None
    if (
        not isinstance(query, dict)
        or query != modulator_query(query.get("accession"))
        or envelope.get("source") != "BRENDA"
        or envelope.get("kind") != "modulators"
        or envelope.get("version") is not None
    ):
        raise ConnectorError("Expected an accession-bound BRENDA modulator envelope.")
    accession = query["accession"]
    rows = validate_modulators(envelope.get("record"), accession)
    if envelope.get("truncated") is not (len(rows) > MODULATOR_LIMIT):
        raise ConnectorError(
            "BRENDA modulator cut differs from the received solutions."
        )
    groups = {}
    for index, row in enumerate(rows[:MODULATOR_LIMIT]):
        key = canonical_json({k: row[k] for k in MODULATOR_FIELDS[:6] if k in row})
        groups.setdefault(key, []).append(index)

    response_hash = digest(canonical_json(envelope["record"]))
    assertions = []
    for indices in groups.values():
        item = _role_record(rows, indices)
        assertion = make_source_assertion(
            MODULATOR_FIELD,
            {"bindings": [deepcopy(rows[i]) for i in indices]},
            "BRENDA",
            f"{accession}:enzyme/{item['enzyme_id']}:{item['role_id']}",
            envelope.get("retrieved_at"),
            subject_ref=f"uniprot:{accession}",
        )
        assertion["normalized_value"] = item
        assertion["source"]["version"] = None
        assertion["source_metadata"] = {
            "rule": "brenda_enzyme_modulators@1",
            "binding_indices": indices,
            "response_hash": response_hash,
            "reference_scope": "shared_by_enzyme_and_role",
            "truncated": envelope["truncated"],
        }
        assertions.append(assertion)
    return {
        "fields": {MODULATOR_FIELD: [a["normalized_value"] for a in assertions]}
        if assertions
        else {},
        "field_source_assertions": {MODULATOR_FIELD: [a["id"] for a in assertions]}
        if assertions
        else {},
        "source_assertions": assertions,
        "relationships": [],
    }
