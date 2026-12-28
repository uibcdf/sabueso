"""Read entry/component measurements without turning them into site-specific assays."""

from copy import deepcopy
from dataclasses import replace
from math import isfinite
from re import fullmatch

from sabueso.mappings.rcsb_ligand_contacts_v1 import RULE as CONTACT_RULE
from sabueso.mappings.rcsb_ligand_contacts_v1 import map_contacts

from .ligand_report import _original
from .molecular_properties import PropertyAnswer, _add_support, _citations
from .quantities import CHEMBL_UNITS, quantity_node, to_quantity
from .snapshot import canonical_json
from .source_assertion_store import generate_source_assertion_id
from .tile import Tile

RULE = "deposited_ligand_measurements@1"
FIELD = "rcsb_binding_affinity"
PATH = "relationships.has_structure"
TILE_FIELD = "ligand_measurement_inputs"
_CONCENTRATION = {k: v for k, v in CHEMBL_UNITS.items() if k != "%"}
_ENERGY = {"kcal/mol": "kcal/mol", "kJ/mol": "kJ/mol"}
_UNITS = {
    **{key: _CONCENTRATION for key in ("IC50", "EC50", "Ki", "Kd")},
    "Ka": {"M-1": "1/molar", "M^-1": "1/molar", "1/M": "1/molar"},
    **{key: _ENERGY for key in ("&Delta;G", "&Delta;H", "-T&Delta;S")},
}


def tile_inputs(entry):
    """One native entry context, even when there is no UniProt mapping."""
    inputs = {
        "object_ref": "pdb:" + entry["rcsb_id"],
        "accession_info": entry.get("rcsb_accession_info"),
        FIELD: entry[FIELD],
    }
    if entry[FIELD]:
        inputs["nonpolymer_entities"] = [
            {
                "comp_id": (
                    row.get("rcsb_nonpolymer_entity_container_identifiers") or {}
                ).get("nonpolymer_comp_id")
            }
            for row in entry.get("nonpolymer_entities") or []
            if isinstance(row, dict)
        ]
        inputs["ligand_contact_inputs"] = {
            "polymer_entities": [
                {
                    "rcsb_polymer_entity_align": entity.get(
                        "rcsb_polymer_entity_align"
                    ),
                    "polymer_entity_instances": [
                        {
                            k: i[k]
                            for k in (
                                "rcsb_polymer_entity_instance_container_identifiers",
                                "rcsb_ligand_neighbors",
                            )
                            if k in i
                        }
                        for i in entity.get("polymer_entity_instances") or []
                    ],
                }
                for entity in entry.get("polymer_entities") or []
            ]
        }
    return deepcopy(inputs)


def _tile_scope(tile, store):
    ref = tile.subject_ref
    field = tile.fields.get(TILE_FIELD)
    record = tile.source_entry().sources[0]["record"]
    if FIELD not in record and field is None:
        yield ref, None, "not_queried"
        return
    path = f"pdb_entry.{TILE_FIELD}"
    if FIELD in record and field:
        value = tile_inputs(record)
        key = generate_source_assertion_id("RCSB PDB", record["rcsb_id"], path, value)
        fact = store.get(key) or {}
        if (
            field.get("source_assertion_ids") == [key]
            and fact.get("subject_ref") == ref == value["object_ref"]
            and fact.get("field_path") == path
            and fact.get("source", {}).get("record_id") == record["rcsb_id"]
            and fact.get("source", {}).get("name") == "RCSB PDB"
            and canonical_json(field.get("value"))
            == canonical_json(value)
            == canonical_json(fact.get("asserted_value"))
        ):
            yield ref, key, None
            return
    yield ref, None, "unavailable"


def _card_scopes(card, store):
    subject = card.id.removeprefix("sabueso:protein:")
    seen = set()
    for rel in card.relationships("has_structure"):
        ref = rel["object_ref"]
        for key in dict.fromkeys(rel["source_assertion_ids"]):
            if (store.get(key) or {}).get("source", {}).get("name") != "RCSB PDB":
                continue
            fact = _original(card, key, PATH)
            raw = fact["asserted_value"] if fact else {}
            valid = (
                fact
                and ref == fact.get("subject_ref") == raw.get("object_ref")
                and ref == "pdb:" + str(fact["source"].get("record_id"))
                and rel.get("subject_ref") == subject == raw.get("subject_ref")
            )
            seen.add(ref)
            yield ref, key if valid else None, None if valid else "unavailable"
    for request in card.quality.get("enrichments", []):
        if request.get("source") != "RCSB PDB" or not request.get("structure"):
            continue
        ref = "pdb:" + request["structure"]
        if ref not in seen:
            yield (
                ref,
                None,
                "not_queried" if request["status"] == "not_queried" else "unavailable",
            )


def _measurement(row):
    if not isinstance(row, dict) or not all(
        isinstance(row.get(k), str) and row[k].strip()
        for k in ("comp_id", "type", "provenance_code", "link", "unit")
    ):
        return None
    n = row.get("value")
    unit = _UNITS.get(row["type"], {}).get(row["unit"])
    identity = row.get("reference_sequence_identity")
    if (
        not fullmatch(r"[A-Z0-9]{1,5}", row["comp_id"])
        or type(n) not in (float, int)
        or (type(n) is float and not isfinite(n))
        or not unit
        or (unit not in _ENERGY.values() and n < 0)
        or (
            identity is not None
            and (type(identity) is not int or not 0 <= identity <= 100)
        )
        or (row.get("symbol") is not None and not isinstance(row["symbol"], str))
    ):
        return None
    return {
        "ligand_ref": "pdb.ligand:" + row["comp_id"],
        "endpoint": row["type"],
        "relation": row.get("symbol"),
        "quantity": to_quantity(quantity_node(n, unit)),
        "provider": row["provenance_code"],
        "link": row["link"],
        "reference_sequence_identity": identity,
        "measurement_scope": "entry_component",
    }


def _contacts(raw):
    """Apply the saved contact rule only to inputs from this same assertion."""
    polymers = (raw.get("ligand_contact_inputs") or {}).get("polymer_entities")
    if not isinstance(polymers, list) or not polymers:
        return {}, "not_queried"
    _, by_code, checks = map_contacts(polymers)
    states = {r["state"] for r in checks["neighbor_scope"]}
    if not states or states == {"not_retained"}:
        return {}, "not_queried"
    incomplete = bool(states & {"not_retained", "unrecognized_shape"}) or any(
        issues for name, issues in checks.items() if name != "neighbor_scope"
    )
    for instances in by_code.values():
        for instance in instances:
            for contact in instance["contacts"]:
                if contact["min_distance"] is not None:
                    contact["min_distance"] = to_quantity(contact["min_distance"])
    return by_code, "partial" if incomplete else None


def _project(raw, scope, items, support):
    if FIELD not in raw:
        return "not_queried"
    rows = raw[FIELD]
    if rows is None or rows == []:
        return "not_stated"
    if not isinstance(rows, list):
        return "unavailable"
    components = {
        r["comp_id"]
        for r in raw.get("nonpolymer_entities") or []
        if isinstance(r, dict) and isinstance(r.get("comp_id"), str)
    }
    contacts, gap = _contacts(raw)
    key = scope["source_assertion_id"]
    rejected = []
    partial = False
    for index, row in enumerate(rows):
        result = _measurement(row)
        if result is None:
            rejected.append(index)
            continue
        code = row["comp_id"]
        instances = contacts.get(code, []) if code in components else []
        status = (
            "unverified_component"
            if code not in components
            else gap or ("reported" if instances else "not_stated")
        )
        partial |= status in ("unverified_component", "partial", "not_queried")
        _add_support(support, [key], len(items))
        items.append(
            {
                **result,
                "structure_ref": scope["structure_ref"],
                "source_index": index,
                "source_assertion_ids": [key],
                "contact_rule": CONTACT_RULE,
                "contact_status": status,
                "contact_instances": deepcopy(instances),
            }
        )
    if rejected:
        scope["unsupported_indices"] = rejected
        if len(rejected) == len(rows):
            return "unavailable"
    return "partial" if rejected or partial else "known"


def read(subject, pin, *, cite):
    """One row per original annotation. Repeated ligand copies stay nested."""
    if isinstance(subject, Tile):
        store = {a["id"]: a for a in subject.source_assertions}
        scopes = _tile_scope(subject, store)
    else:
        store = subject.source_assertion_store
        scopes = _card_scopes(subject, store)
    items, support, coverage = [], {}, []
    for ref, key, gap in scopes:
        scope = {"structure_ref": ref, "source_assertion_id": key}
        if key:
            raw = store.get(key)["asserted_value"]
            scope["accession_info"] = deepcopy(raw.get("accession_info"))
            if FIELD in raw:
                support.setdefault(key, [])
            gap = _project(raw, scope, items, support)
        scope["status"] = gap
        coverage.append(scope)
    states = {s["status"] for s in coverage}
    if items:
        status = "known" if states <= {"known", "not_stated"} else "partial"
    elif "not_stated" in states and len(states) > 1:
        # A checked empty entry cannot close the scope of another deposit.
        status = "partial"
    elif "unavailable" in states:
        status = "unavailable"
    elif "not_queried" in states or not states:
        status = "not_queried"
    else:
        status = "not_stated"
    citations = []
    if cite:
        from sabueso.tools.db._rcsb_entry import revision

        for source in _citations(store, support, pin):
            raw = store.get(source.assertion_id)["asserted_value"]
            rev = revision(raw.get("accession_info"))
            citations.append(
                replace(source, locator=[FIELD], revision=list(rev) if rev else None)
            )
    return PropertyAnswer(
        items if items or status == "not_stated" else None,
        citations,
        status=status,
        coverage=coverage,
        selection_rule=RULE,
    )
