"""Acquire only missing requests, using the same readers as protein resolution."""

from contextlib import contextmanager, nullcontext

from sabueso._private.smonitor.outcomes import report_outcomes
from sabueso.enrichers import Context, run_stage

from .aggregator import build_card_from_mapping
from .card_enrichment import PROVIDERS, SOURCES, route, scope, set_scope
from .errors import StorageError
from .merge import merge_mapping_results
from .source_acquisition import _trace, collecting


def _targets(anchor, primary, entry, resolver):
    targets = (primary.get("source_metadata") or {}).get("chembl_targets")
    if targets is None:
        # Legacy input. Verify the exact entry version before taking any links.
        original, _ = resolver.entry(anchor)
        version = primary["source"].get("version")
        if (
            not version
            or original.get("primaryAccession") != anchor
            or str((original.get("entryAudit") or {}).get("entryVersion"))
            != str(version)
            or (original.get("sequence") or {}).get("value")
            != entry["sequence"]["value"]
        ):
            raise StorageError(
                "Cannot recover target links from a different UniProt entry or version. Refresh explicitly."
            )
        targets = [
            r["id"]
            for r in original.get("uniProtKBCrossReferences") or []
            if r.get("database") == "ChEMBL"
        ]
    if not isinstance(targets, list) or any(
        not isinstance(t, str) or not t.startswith("CHEMBL") or not t[6:].isdigit()
        for t in targets
    ):
        raise StorageError("Invalid retained ChEMBL targets.")
    entry["uniProtKBCrossReferences"].extend(
        {"database": "ChEMBL", "id": target} for target in targets
    )


def _read(card, report, clients, inputs):
    from sabueso.resolver import EntityResolver
    from sabueso.tools.card.protein import (
        _bindingdb,
        _chembl,
        _link_chembl,
        _structures,
    )

    anchor, primary, entry = inputs
    pending = report["acquire"]
    resolver = clients["resolver"] or EntityResolver()
    if "chembl" in pending:
        _targets(anchor, primary, entry, resolver)
        if "chembl" in report["retained"]:
            captured = {
                r.get("target")
                for r in card.quality["enrichments"]
                if route(r) == "chembl" and r["status"] not in ("error", "not_queried")
            }
            entry["uniProtKBCrossReferences"] = [
                r
                for r in entry["uniProtKBCrossReferences"]
                if r["database"] != "ChEMBL" or r["id"] not in captured
            ]
    # Context alone can read the original assertions and author numbering.
    # Only newly acquired mappings enter the subsequent aggregation.
    mappings = []
    original = {
        "relationships": card.relationships(),
        "source_assertions": card.source_assertion_store.to_list(),
    }
    if "rhea" in pending:
        path = "annotations.catalytic_activity"
        original["field_source_assertions"] = {
            path: (card.get(path) or {}).get("source_assertion_ids", [])
        }
    context = Context(
        anchor, entry, [original], tuple(card.quality.get("enrichments", ()))
    )
    records = []
    identities = []
    for key, detail in report["blocked"].items():
        value = report["requested"][key]
        record = (
            PROVIDERS[key].request_record(context, value)
            if key in PROVIDERS
            else {
                "source": SOURCES[key],
                "identifier": anchor,
                "request_options": value,
            }
        )
        records.append({**record, "status": "not_queried", "detail": detail})
    if "structures" in pending:
        _structures(
            anchor,
            entry["sequence"]["value"],
            entry["sequence"]["length"],
            pending["structures"],
            pending["structures"],
            clients["rcsb_client"] or resolver.rcsb,
            mappings,
            records,
        )
    requested = {
        key: (value, clients[PROVIDERS[key].client_argument])
        for key, value in pending.items()
        if key in PROVIDERS
    }

    def stage(name):
        context.mappings = [original, *mappings]
        run_stage(name, context, requested, mappings, records)

    stage("after_structures")
    if "chembl" in pending:
        _chembl(
            anchor,
            entry,
            pending["chembl"],
            clients["chembl_client"],
            mappings,
            records,
        )
    stage("after_chembl")
    if "bindingdb" in pending:
        _bindingdb(
            anchor,
            pending["bindingdb"],
            clients["bindingdb_client"],
            clients["unichem_client"],
            mappings,
            records,
            identities,
        )
    if "bindingdb" in pending or (
        "chembl" in pending
        and any(
            route(r) == "bindingdb" and r["status"] == "added"
            for r in card.quality.get("enrichments", [])
        )
    ):
        _link_chembl([original, *mappings], clients["chembl_client"], identities)
    stage("after_bioactivity")
    return mappings, records, identities


def _merge(card, anchor, mappings, identities):
    if not mappings:
        return
    combined = merge_mapping_results(mappings)
    # Relationships can cite existing support. Preserve it without reselecting
    # or reinterpreting any field of the original Card.
    referenced = {
        key for row in combined["relationships"] for key in row["source_assertion_ids"]
    }
    combined["source_assertions"].extend(
        fact
        for key in sorted(referenced)
        if (fact := card.source_assertion_store.get(key)) is not None
    )
    added = build_card_from_mapping(
        combined,
        meta={"entity_type": "protein"},
        card_id=card.id,
        entity_subjects={f"uniprot:{anchor}"},
        selection_rules=card.selection_rules,
    )
    for parent, fields in added.sections.items():
        for key, node in fields.items():
            if key in card.sections.get(parent, {}):
                raise StorageError(
                    f"Cannot replace the existing field {parent}.{key} during enrichment."
                )
            card.sections.setdefault(parent, {})[key] = node
    for fact in added.source_assertion_store.to_list():
        card.source_assertion_store.add(fact)
    for rel in added.relationships():
        card.relationship_store.add(rel)
    for key, rows in added.quality.items():
        card.quality.setdefault(key, []).extend(rows)
    for ref, records in identities:
        card.register_identity(ref, records, "small_molecule", {"by": "UniChem"})


def _records(card, report, owners, records):
    from sabueso.tools.resolve import _not_asked

    old = card.quality.get("enrichments", [])

    def request(row):
        if route(row) == "rhea":
            return "rhea", row.get("identifier")
        return route(row), row.get("structure"), row.get("target")

    previous = {request(r): scope(card, r) for r in old if route(r)}
    for row in records:
        set_scope(card, row, previous.get(request(row), set()) | owners[route(row)])
    # A retry supersedes only the failed request, never another target or deposit.
    retried = {request(r) for r in records}
    retained = [r for r in old if request(r) not in retried]
    joined = retained + records
    if "structures" in report["acquire"]:
        ids = list(
            dict.fromkeys(
                r["structure"]
                for r in joined
                if route(r) == "structures" and r.get("structure")
            )
        )
        if report["requested"]["structures"] == "all" and set(ids) == set(
            report["retained"]["structures"] + report["acquire"]["structures"]
        ):
            ids = "all"
        for r in joined:
            if route(r) == "structures":
                r["request_options"] = ids
    if joined:
        card.quality["enrichments"] = joined
    if report["blocked"]:
        terms = card.quality["terms_profile"]
        excluded = {
            row["source"]: row
            for row in [*terms.get("excluded", []), *report["excluded"]]
        }
        terms["excluded"] = [excluded[s] for s in sorted(excluded)]
    _not_asked(card)
    report_outcomes(records, subject=card.id)


def acquire(card, report, owners, clients, inputs):
    with acquisition(card, report):
        mappings, records, identities = _read(card, report, clients, inputs)
        _merge(card, inputs[0], mappings, identities)
        _records(card, report, owners, records)


@contextmanager
def acquisition(card, report):
    """Extend the same capture and produce an operation-local trace."""
    from sabueso.tools.db import _archive, _http

    mode = _archive.active()
    previous = card.quality.get("retrievals")
    if mode and previous and previous["archive"] != mode.path.name:
        raise StorageError("Use the original retrieval archive to extend this Card.")
    with (
        collecting() as reads,
        _http.noting_retries() as retried,
        _archive.collecting() if mode else nullcontext([]) as made,
    ):
        try:
            yield
        except Exception as error:
            error.acquisition_trace = _trace(reads, "failed")
            raise
    if made:
        manifest = _archive.manifest(mode, made)
        if previous:
            manifest["records"][:0] = previous["records"]
        card.quality["retrievals"] = manifest
    if retried:
        card.quality.setdefault("retries", []).extend(_http.retries_summary(retried))
    card._acquisition_trace = _trace(reads, "resolved", card)
    card._acquisition_trace["input_card_refs"] = [report["card_ref"]]
