"""SABIO-RK kinetic law entries. Each observation belongs to the full construct."""

import math
import re
from copy import deepcopy

from sabueso.core.errors import ConnectorError
from sabueso.core.quantities import KINETIC_TEMPERATURES, KINETIC_UNITS, quantity_node
from sabueso.core.snapshot import canonical_json, digest
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.mappings.uniprot_isoforms import BASE

SOURCE = "SABIO-RK"
FIELD = "annotations.enzyme_kinetics"
RULE = "sabio_rk_kinetic_entry@1"
PAGE_SIZE = 10
MAX_PAGES = 10
ENTRY_LIMIT = PAGE_SIZE * MAX_PAGES

VALUES = ("start", "end", "standard_deviation")


def query_for(accession):
    if not isinstance(accession, str) or not re.fullmatch(BASE, accession):
        raise ConnectorError("SABIO-RK requires an exact base UniProt accession.")
    return {"q": f"UniprotID:{accession}", "pageSize": PAGE_SIZE}


def _object(value, *required):
    if not isinstance(value, dict) or not set(required) <= value.keys():
        raise ConnectorError(f"Incomplete SABIO-RK object. Expected {required}.")
    return value


def _array(value):
    if not isinstance(value, list):
        raise ConnectorError("Invalid SABIO-RK array.")
    return value


def _text(value):
    if value is not None and not isinstance(value, str):
        raise ConnectorError("Expected SABIO-RK text or null.")
    return value


def _id(value):
    if value is not None and (type(value) is not int or value < 0):
        raise ConnectorError("Invalid SABIO-RK identifier.")
    return value


def compound_query(identifier):
    """Only a positive native compound ID can identify a chemical participant."""
    if (
        not isinstance(identifier, str)
        or not re.fullmatch(r"[1-9][0-9]{0,18}", identifier)
        or int(identifier) >= 2**63
    ):
        raise ConnectorError("Expected a positive SABIO-RK compound ID.")
    return {"compound_id": identifier}


def validate_compound(record, identifier):
    compound_query(identifier)
    _object(
        record,
        "id",
        "name",
        "synonyms",
        "inchi",
        "inchi_key",
        "smiles",
        "external_links",
        "date_created",
        "date_modified",
    )
    if _id(record["id"]) != int(identifier):
        raise ConnectorError("SABIO-RK compound differs from the requested ID.")
    for field in ("name", "date_created", "date_modified"):
        if not (_text(record[field]) or "").strip():
            raise ConnectorError(f"Missing SABIO-RK compound {field}.")
    for field in ("synonyms", "inchi", "inchi_key", "smiles"):
        if any(not isinstance(item, str) for item in _array(record[field])):
            raise ConnectorError(f"Invalid SABIO-RK compound {field}.")
    for link in _array(record["external_links"]):
        _object(link, "ext_name", "ext_id")
        if not all(isinstance(link[k], str) for k in ("ext_name", "ext_id")):
            raise ConnectorError("Invalid SABIO-RK external compound link.")


def _interval(node, unit, *, parameter=False):
    _object(node, "start_value", "end_value")
    numbers = [node["start_value"], node["end_value"]]
    if parameter:
        numbers.append(node["standard_deviation"])
    for value in numbers:
        if value is not None and (
            type(value) not in (int, float)
            or (isinstance(value, int) and value.bit_length() > 1023)
            or not math.isfinite(value)
        ):
            raise ConnectorError("Invalid numeric SABIO-RK parameter or condition.")
    status = (
        "unquantified"
        if all(v is None for v in numbers)
        else "unit_unresolved"
        if not unit
        else "reported"
    )
    return {
        "status": status,
        **{
            key: quantity_node(val, unit) if unit else None
            for key, val in zip(VALUES, numbers)
        },
    }


def _parameter(index, p):
    _object(
        p, "parameter_type", "name", "role", "unit", "species", "standard_deviation"
    )
    u = _text(_object(p["unit"], "name")["name"])
    kind = _object(p["parameter_type"], "name")
    species = _object(p["species"], "species_key")
    return {
        "index": index,
        "name": _text(p["name"]),
        "role": _text(p["role"]),
        "type": _text(kind["name"]),
        "sbo_term": _text(kind.get("sbo_term")),
        "species_key": _text(species["species_key"]),
        "comment": _text(p.get("comment")),
        "reported_unit": u,
        **_interval(p, KINETIC_UNITS.get(u), parameter=True),
    }


def _construct(enzyme, accession):
    _object(enzyme, "proteins", "wildtype", "mutant_spec")
    references = []
    components = []
    unresolved = False
    for part in _array(enzyme["proteins"]):
        _object(part, "uniprot_id", "stoch_value")
        token = _text(part["uniprot_id"])
        stoichiometry = _text(part["stoch_value"])
        if token and re.fullmatch(BASE + r"(?:-[1-9][0-9]*)?", token):
            components.append({"accession": token, "stoichiometry": stoichiometry})
        else:
            # The aggregate expression is a description of the complex. It
            # must never add another copy to the list of individual proteins.
            references.append(token)
            unresolved = True
    ids = {c["accession"] for c in components}
    if accession not in ids:
        raise ConnectorError("SABIO-RK entry lacks the requested protein component.")
    if len(ids) > 1:
        scope = "mixed_complex"
    elif len(components) == 1 and (
        not unresolved
        or references == [f"({accession})*{components[0]['stoichiometry']}"]
    ):
        scope = "single_accession"
    else:
        scope = "unresolved"
    recombinant = enzyme.get("is_recombinant")
    if recombinant is not None and type(recombinant) is not bool:
        raise ConnectorError("Invalid SABIO-RK recombinant flag.")
    return {
        "composition": scope,
        "components": components,
        "expressions": references,
        "variant": _text(enzyme["wildtype"]),
        "description": _text(enzyme["mutant_spec"]),
        "recombinant": recombinant,
        "expressed_in": _text(enzyme.get("expressed_in")),
    }


def _participant(item):
    _object(item, "compound", "role", "stoch_value")
    compound = _object(item["compound"], "id", "name")
    return {
        "compound_id": _id(compound["id"]),
        "name": _text(compound["name"]),
        "role": _text(item["role"]),
        "stoichiometry": _text(item["stoch_value"]),
    }


def _entry(row, accession):
    _object(
        row,
        "id",
        "schema",
        "general",
        "reaction",
        "kineticlaw",
        "publication",
        "enzyme_description",
        "experimental_conditions",
    )
    if row["schema"] != "draft.v1.schema.json" or not _id(row["id"]):
        raise ConnectorError("Unrecognized SABIO-RK entry ID or schema.")
    general = _object(row["general"], "organism", "publication_id", "experiment_type")
    organism = _object(general["organism"], "name", "ncbi_taxonomy_id")
    publication = _object(row["publication"], "publication_id", "pubmed_id")
    if _id(general["publication_id"]) != _id(publication["publication_id"]):
        raise ConnectorError("SABIO-RK publication IDs disagree.")
    enzyme = _object(row["enzyme_description"], "ec_number")
    reaction = _object(row["reaction"], "id", "equation", "species")
    law = _object(
        row["kineticlaw"], "parameter", "reversible", "kinlaw_type", "formula"
    )
    conditions = _object(
        row["experimental_conditions"], "envvar_ph", "envvar_temperature", "buffer"
    )
    temp = _object(conditions["envvar_temperature"], "unit")
    temperature_unit = _text(temp["unit"])
    return {
        "entry_id": row["id"],
        "publication_id": publication["publication_id"],
        "pubmed_id": _text(publication["pubmed_id"]),
        "organism": _text(organism["name"]),
        "taxon_id": _id(organism["ncbi_taxonomy_id"]),
        "experiment_type": _text(general["experiment_type"]),
        "comment": _text(general.get("comment")),
        "ec_number": _text(enzyme["ec_number"]),
        "construct": _construct(enzyme, accession),
        "reaction": {
            "id": _id(reaction["id"]),
            "equation": _text(reaction["equation"]),
            "participants": [_participant(p) for p in _array(reaction["species"])],
        },
        "conditions": {
            "ph": _interval(conditions["envvar_ph"], "dimensionless"),
            "temperature": {
                "reported_unit": temperature_unit,
                **_interval(temp, KINETIC_TEMPERATURES.get(temperature_unit)),
            },
            "buffer": _text(conditions["buffer"]),
            "comment": _text(conditions.get("comment")),
        },
        "law": _text(_object(law["kinlaw_type"], "name")["name"]),
        "reversibility": _text(law["reversible"]),
        "formula": _text(law["formula"]),
        "parameters": [
            _parameter(i, p) for i, p in enumerate(_array(law["parameter"]))
        ],
    }


def page_total(page, index, expected=None):
    """Validate the native one-based page, including the empty-result convention."""
    _object(page, "meta", "data")
    meta = _object(page["meta"], "page", "page_size", "total_count", "total_pages")
    total = _id(meta["total_count"])
    if total is None or (expected is not None and total != expected):
        raise ConnectorError("SABIO-RK result count changed during retrieval.")
    pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
    if (
        _id(meta["page"]) != index
        or _id(meta["page_size"]) != PAGE_SIZE
        or _id(meta["total_pages"]) != pages
        or index > max(1, pages)
        or len(_array(page["data"])) != min(PAGE_SIZE, total - (index - 1) * PAGE_SIZE)
    ):
        raise ConnectorError("Incomplete or inconsistent SABIO-RK pagination.")
    return total


def project(pages, accession):
    """Check entry identities and prepare one reading per original experiment."""
    if not _array(pages):
        raise ConnectorError("Missing SABIO-RK response.")
    seen = set()
    entries = []
    total = None
    for page_no, page in enumerate(pages, 1):
        total = page_total(page, page_no, total)
        for row in page["data"]:
            entry = _entry(row, accession)
            if entry["entry_id"] in seen:
                raise ConnectorError("Repeated SABIO-RK kinetic entry.")
            seen.add(entry["entry_id"])
            entries.append(entry)
    if len(pages) > MAX_PAGES or len(entries) != min(total, ENTRY_LIMIT):
        raise ConnectorError("SABIO-RK page set is incomplete.")
    return entries, total


def map_kinetics(response):
    query = response.get("query") if isinstance(response, dict) else None
    if (
        not isinstance(query, dict)
        or not isinstance(query.get("q"), str)
        or response.get("source") != SOURCE
        or response.get("kind") != "kinetics"
        or response.get("version") is not None
    ):
        raise ConnectorError("Expected a SABIO-RK kinetic entry query.")
    accession = query["q"].removeprefix("UniprotID:")
    pages = response.get("record")
    hashes = response.get("page_sha256")
    timestamps = response.get("page_retrieved_at")
    if (
        query != query_for(accession)
        or not isinstance(hashes, list)
        or not isinstance(pages, list)
        or len(hashes) != len(pages)
        or not isinstance(timestamps, list)
        or not timestamps
        or len(timestamps) != len(pages)
        or timestamps[-1] != response.get("retrieved_at")
        or not all(v is None or isinstance(v, str) for v in timestamps)
        or not all(
            isinstance(v, str) and re.fullmatch("[a-f0-9]{64}", v) for v in hashes
        )
        or digest(canonical_json([query, hashes, pages]))
        != response.get("response_hash")
    ):
        raise ConnectorError("SABIO-RK pages differ from the checked response.")
    entries, total = project(pages, accession)
    if response.get("truncated") is not (
        total > len(entries)
    ) or entries != response.get("entries"):
        raise ConnectorError("SABIO-RK selection differs from its original pages.")
    assertions = []
    for i, entry in enumerate(entries):
        page, index = divmod(i, PAGE_SIZE)
        fact = make_source_assertion(
            FIELD,
            deepcopy(pages[page]["data"][index]),
            SOURCE,
            str(entry["entry_id"]),
            timestamps[page],
            subject_ref=f"uniprot:{accession}",
        )
        fact["normalized_value"] = entry
        fact["source_metadata"] = {
            "rule": RULE,
            "page": page + 1,
            "row_index": index,
            "page_sha256": hashes[page],
            "truncated": response["truncated"],
        }
        assertions.append(fact)
    return {
        "fields": {FIELD: entries} if assertions else {},
        "field_source_assertions": {FIELD: [a["id"] for a in assertions]}
        if assertions
        else {},
        "source_assertions": assertions,
        "relationships": [],
    }
