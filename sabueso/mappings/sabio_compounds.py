"""Exact structures of explicitly selected SABIO-RK reaction participants."""

import re
from copy import deepcopy

from sabueso.core.errors import ConnectorError
from sabueso.core.relationship_store import make_derivation, make_relationship
from sabueso.core.snapshot import canonical_json, digest
from sabueso.core.source_assertion_store import (
    assertion_value,
    generate_source_assertion_id,
    make_source_assertion,
)

from .molecule_identity import STANDARD_INCHIKEY, map_pubchem_identity
from .sabio_rk import SOURCE, compound_query, validate_compound

RULE = "sabio_rk_compound_identity@1"
PREFIX = "sabio_rk.compound:"
INCHI = "identifiers.inchi"
KEY = "identifiers.inchikey"
ROLES = {"Substrate", "Product", "Inhibitor", "Activator", "Cofactor", "OtherModifier"}


def participant_ref(item):
    """Exclude catalysts and placeholders even when the species has a name."""
    number = item.get("compound_id")
    if type(number) is int and 0 < number < 2**63 and item.get("role") in ROLES:
        return f"{PREFIX}{number}"
    return None


def _descriptors(record):
    inchis, keys = set(record["inchi"]), set(record["inchi_key"])
    if len(inchis) > 1 or len(keys) > 1:
        return None, None, None, "conflicting_descriptors"
    if not inchis:
        return None, None, None, "no_standard_inchi"
    inchi = inchis.pop()
    if not re.fullmatch(r"InChI=1S/\S+", inchi):
        return None, None, None, "nonstandard_descriptors"
    if keys:
        key = keys.pop()
        if not STANDARD_INCHIKEY.fullmatch(key):
            return None, None, None, "nonstandard_descriptors"
        return inchi, key, None, None

    cids = {
        link["ext_id"]
        for link in record["external_links"]
        if link["ext_name"] == "pubchem_compound"
    }
    if len(cids) > 1:
        return None, None, None, "conflicting_pubchem_links"
    if not cids:
        return None, None, None, "no_standard_inchikey"
    cid = cids.pop()
    if not re.fullmatch(r"[1-9][0-9]{0,18}", cid):
        return None, None, None, "invalid_pubchem_link"
    return inchi, None, cid, None


def _check(query, checksum, response_hash, record):
    if not isinstance(query, dict) or query != compound_query(query.get("compound_id")):
        raise ConnectorError("Expected a SABIO-RK compound query.")
    validate_compound(record, query["compound_id"])
    if (
        not isinstance(checksum, str)
        or not re.fullmatch("[a-f0-9]{64}", checksum)
        or response_hash != digest(canonical_json([query, checksum, record]))
    ):
        raise ConnectorError("SABIO-RK compound differs from the checked response.")
    return _descriptors(record)


def _checked(response):
    if (
        not isinstance(response, dict)
        or response.get("source") != SOURCE
        or response.get("kind") != "compound"
        or response.get("version") is not None
    ):
        raise ConnectorError("Expected a SABIO-RK compound envelope.")
    return _check(
        response.get("query"),
        response.get("sha256"),
        response.get("response_hash"),
        response.get("record"),
    )


def linked_cid(response):
    """At most one explicitly cited compound, only if a native key is absent."""
    return _checked(response)[2]


def _pubchem_mapping(pubchem, cid, inchi):
    if pubchem is None:
        return None, None, "pubchem_not_queried"
    if (
        pubchem.get("source") != "PubChem"
        or pubchem.get("kind") != "compound"
        or pubchem.get("query") != {"cid": cid}
    ):
        raise ConnectorError("Expected the exact PubChem compound query.")
    record = pubchem.get("record")
    table = record.get("PropertyTable") if isinstance(record, dict) else None
    rows = table.get("Properties") if isinstance(table, dict) else None
    if (
        not isinstance(rows, list)
        or len(rows) != 1
        or not isinstance(rows[0], dict)
        or type(rows[0].get("CID")) is not int
        or str(rows[0]["CID"]) != cid
    ):
        raise ConnectorError("PubChem did not return the single cited CID.")
    if not rows[0].get("InChI"):
        return None, None, "pubchem_inchi_missing"
    if rows[0]["InChI"] != inchi:
        return None, None, "pubchem_inchi_mismatch"
    mapping, key = map_pubchem_identity(record, pubchem["retrieved_at"])
    if not key or not STANDARD_INCHIKEY.fullmatch(key):
        return None, None, "no_standard_inchikey"
    return mapping, key, None


def map_compound_identity(response, pubchem=None):
    """Return a derived link. A key from PubChem always cites both providers."""
    inchi, key, cid, reason = _checked(response)
    if reason:
        return None, None, reason
    identifier = response["query"]["compound_id"]
    ref = PREFIX + identifier
    retrieved = response["retrieved_at"]
    native = make_source_assertion(
        INCHI,
        deepcopy(response["record"]),
        SOURCE,
        identifier,
        retrieved,
        subject_ref=ref,
    )
    native["normalized_value"] = inchi
    native["source_metadata"] = {
        k: deepcopy(response[k]) for k in ("query", "sha256", "response_hash")
    }
    if cid:
        mapping, key, reason = _pubchem_mapping(pubchem, cid, inchi)
        if reason:
            return None, None, reason
    else:
        stated = make_source_assertion(
            KEY, key, SOURCE, identifier, retrieved, subject_ref=ref
        )
        mapping = {
            "fields": {KEY: key},
            "field_source_assertions": {KEY: [stated["id"]]},
            "source_assertions": [stated],
            "relationships": [],
        }
    mapping["fields"][INCHI] = inchi
    mapping["source_assertions"].append(native)
    ids = mapping["field_source_assertions"]
    ids.setdefault(INCHI, []).insert(0, native["id"])
    inputs = ids[INCHI] + ids[KEY]
    mapping["relationships"].append(
        make_relationship(
            ref,
            "same_as",
            f"inchikey:{key}",
            source_assertion_ids=inputs,
            derivation=make_derivation(RULE, inputs, {"pubchem_cid": cid}),
        )
    )
    return mapping, key, None


def supports_compound_identity(card, rel, anchor):
    """Recheck every original used by the bridge on a retained molecular Card."""
    inputs = rel.get("source_assertion_ids")
    derivation = rel.get("derivation")
    if (
        not isinstance(inputs, list)
        or len(inputs) not in (2, 3)
        or not isinstance(derivation, dict)
        or derivation.get("rule") != RULE
        or derivation.get("inputs") != inputs
        or rel["object_ref"] != anchor
        or not all(isinstance(k, str) for k in inputs)
    ):
        return False
    facts = [card.source_assertion_store.get(k) for k in inputs]
    if not all(facts):
        return False
    record = facts[0].get("asserted_value")
    meta = facts[0].get("source_metadata")
    if not isinstance(meta, dict):
        return False
    try:
        inchi, key, cid, reason = _check(
            meta.get("query"), meta.get("sha256"), meta.get("response_hash"), record
        )
    except ConnectorError:
        return False
    identifier = meta["query"]["compound_id"]
    if reason or derivation.get("parameters") != {"pubchem_cid": cid}:
        return False
    ref = PREFIX + identifier
    expected = [(SOURCE, identifier, ref, INCHI, record, inchi)]
    if cid:
        key = anchor.removeprefix("inchikey:")
        expected.extend(
            [
                ("PubChem", cid, "pubchem:" + cid, INCHI, inchi, inchi),
                ("PubChem", cid, "pubchem:" + cid, KEY, key, key),
            ]
        )
    else:
        expected.append((SOURCE, identifier, ref, KEY, key, key))
    if (
        len(expected) != len(facts)
        or rel["subject_ref"] != ref
        or not STANDARD_INCHIKEY.fullmatch(key)
        or anchor != "inchikey:" + key
    ):
        return False
    for fact, supplied, (provider, rid, subject, field, raw, value) in zip(
        facts, inputs, expected
    ):
        source = fact.get("source") or {}
        if (
            source.get("name") != provider
            or source.get("record_id") != rid
            or fact.get("subject_ref") != subject
            or fact.get("field_path") != field
            or fact.get("asserted_value") != raw
            or assertion_value(fact) != value
            or fact.get("id") != supplied
            or supplied != generate_source_assertion_id(provider, rid, field, raw)
        ):
            return False
    return True
