"""Local inverse of explicit protein source requests. Never remove a shared input."""

from .card_enrichment import PROVIDERS, SOURCES, route
from .errors import StorageError

_FIELDS = {(e.source, path): key for key, e in PROVIDERS.items() for path in e.areas}


def _owner(fact):
    source = fact["source"]["name"]
    path = fact["field_path"]
    if source == "RCSB PDB" and path == "relationships.has_structure":
        return "structures", fact["source"]["record_id"].upper()
    if path in {"relationships.has_bioactivity", "relationships.has_bioactivity.assay"}:
        return {"ChEMBL": "chembl", "BindingDB": "bindingdb"}.get(source), None
    return _FIELDS.get((source, path)), None


def _referenced(value, removed):
    if isinstance(value, dict):
        return any(k in removed or _referenced(v, removed) for k, v in value.items())
    if isinstance(value, (tuple, list)):
        return any(_referenced(v, removed) for v in value)
    if isinstance(value, str) and value.startswith(
        (
            "sabio-rk:comparison@1:",
            "site-effect@1:",
            "site-effect@2:",
            "site-measurement@1:",
            "site-mutation@1:",
            "site-input@1:",
        )
    ):
        return value.rsplit(":", 1)[-1] in removed
    return isinstance(value, str) and value in removed


def _structures(entry, removed, kept):
    from sabueso.mappings.uniprot import map_protein

    ids = {pdb for key, pdb in removed if key == "structures" and pdb}
    if not ids:
        return {}
    deposits = [r for r in kept if route(r) == "structures"]
    remaining = [r["structure"] for r in deposits if r.get("structure")]
    for row in deposits:
        row["request_options"] = remaining
    if any(
        r.get("source") in {"SKEMPI", "SAbDab"}
        and r.get("status") == "added"
        and ids.intersection(r.get("structures", ids))
        for r in kept
    ):
        raise StorageError(
            "Remove the dependent interface annotations together with their deposited numbering."
        )
    # A deposited entry merges into an existing UniProt relationship. Recreate
    # its original projection and require the exact surviving assertion IDs.
    return {
        r["id"]: r
        for r in map_protein(entry, "")["relationships"]
        if r["predicate"] == "has_structure"
    }


def _remove_fields(card, drop):
    for parent, fields in list(card.sections.items()):
        if not isinstance(fields, dict):
            continue
        for field, node in list(fields.items()):
            if not isinstance(node, dict):
                continue
            ids = set(node.get("source_assertion_ids", []))
            if ids & drop:
                if ids - drop:
                    raise StorageError(
                        f"Cannot prune mixed source support for {parent}.{field}."
                    )
                del fields[field]
                if not fields:
                    del card.sections[parent]


def _remove_links(card, drop, originals):
    removed = set()
    store = card.relationship_store.store
    for key, rel in list(store.items()):
        ids = set(rel.get("source_assertion_ids", []))
        if not ids & drop:
            continue
        remaining = ids - drop
        if remaining:
            if (
                key not in originals
                or set(originals[key]["source_assertion_ids"]) != remaining
            ):
                raise StorageError("Cannot separate shared relationship support.")
            store[key] = originals[key]
        else:
            removed.add(key)
            del store[key]
    return removed


def _assay_identities(card, removed):
    # The protein builder adds UniChem identities when BindingDB is requested,
    # including ChEMBL-only anchors for comparison across these two sources.
    if not {"chembl", "bindingdb"} & removed:
        return
    if any(
        r["source"] == "PubChem BioAssay" for r in card.quality.get("enrichments", [])
    ):
        raise StorageError(
            "PubChem copies share assay and identity support. Keep this Card and build a separate one with the desired sources."
        )
    linked = set()
    for row in card.relationships("has_bioactivity"):
        qualifiers = row.get("qualifiers") or {}
        if qualifiers.get("source") in (None, "BindingDB"):
            linked.update((row["object_ref"], qualifiers.get("parent_molecule")))
    for key, identity in list(card.entity_identities.items()):
        if identity.get("resolved") != {"by": "UniChem"}:
            continue
        records = identity.get("records") or []
        if linked.isdisjoint(records):
            continue
        if any(r.startswith("bindingdb:") for r in records):
            if "bindingdb" in removed:
                del card.entity_identities[key]
        elif all(r.startswith("chembl:") for r in records):
            remaining = sorted(set(records) - linked)
            if remaining:
                identity["records"] = remaining
            else:
                del card.entity_identities[key]


def project(card, removed, entry, kept):
    originals = _structures(entry, removed, kept)
    facts = card.source_assertion_store.store
    drop = {key for key, fact in facts.items() if _owner(fact) in removed}
    _assay_identities(card, {key for key, _ in removed})
    _remove_fields(card, drop)
    discarded = _remove_links(card, drop, originals)
    for key in drop:
        del facts[key]
    if kept:
        card.quality["enrichments"] = kept
    else:
        card.quality.pop("enrichments", None)
    terms = card.quality.get("terms_profile")
    if terms and terms.get("excluded"):
        released = {SOURCES[k] for k, _ in removed}
        if "BindingDB" in released:
            released.add("UniChem")
        released.difference_update(r["source"] for r in kept)
        terms["excluded"] = [
            r for r in terms["excluded"] if r["source"] not in released
        ]
    # Keep notes, manually added facts, original acquisition history and
    # unrelated contexts. Refuse a dangling citation anywhere in the result.
    if _referenced(card._content(), drop | discarded):
        raise StorageError(
            "Retained records cite this source. Prune the dependent records together or keep the original scope."
        )
