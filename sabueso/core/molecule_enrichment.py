"""Extend a retained standard InChIKey without re-resolving its seed record."""

from collections import defaultdict
from copy import deepcopy
from inspect import signature

from sabueso._private.argdigest import arg_digest
from sabueso._private.smonitor.outcomes import report_outcomes
from sabueso.mappings.molecule_identity import is_standard_inchikey, linked_records

from .aggregator import build_card_from_mapping
from .card import CARD_SCHEMA_VERSION
from .card_pruning import _referenced
from .errors import ArgumentError, ConnectorError, RecordNotFoundError, StorageError
from .ligand_report import _original
from .relationship_store import RelationshipStore
from .source_assertion_store import SourceAssertionStore, assertion_value

RULE = "molecule_enrichment_scope@1"
SOURCES = {
    "unichem": "UniChem",
    "chembl": "ChEMBL",
    "pubchem": "PubChem",
    "chebi": "ChEBI",
}
CONCEPTS = {
    "chemical_classes": "chebi",
    "chemical_roles": "chebi",
    "chebi_id": "chebi",
    "chembl_id": "chembl",
    "aromatic_rings": "chembl",
    "connectivity_smiles": "pubchem",
    "pubchem_cid": "pubchem",
}


@arg_digest()
def _validated(
    *,
    profile=None,
    unichem=False,
    chebi=False,
    pubchem=False,
    chembl_client=None,
    ccd_client=None,
    pubchem_client=None,
    chebi_client=None,
    unichem_client=None,
    skip_digestion=False,
):
    return locals()


def _request(options, removing=False):
    from .molecular_query import _properties

    opts = dict(options)
    args = {
        k: opts.pop(k)
        for k in signature(_validated).parameters
        if k in opts and k != "skip_digestion"
    }
    if removing and any(k.endswith("_client") for k in args):
        raise ArgumentError("Pruning is local. Supply only the scope to remove.")
    valid = _validated(**args)
    owners = defaultdict(set)
    for name in _properties("cards", tuple(CONCEPTS), opts) if opts else ():
        owners[CONCEPTS[name]].add(name)
    for key in ("unichem", "chebi", "pubchem"):
        if valid[key]:
            owners[key].add(key)
        elif key in args and key in owners:
            raise ArgumentError(
                "A selected property needs this provider.", argument=key
            )
    if valid["profile"]:
        if owners or (removing and valid["profile"] != "identity@1"):
            raise ArgumentError(
                "Choose one profile alone or individual molecular properties."
            )
        if not removing:
            from sabueso.resolver.loader import load_enrichment_profiles

            for key, enabled in load_enrichment_profiles()[valid["profile"]][
                "small_molecule"
            ].items():
                if enabled:
                    owners[key].add(key)
    elif not owners:
        raise ArgumentError("Select a supported small-molecule property or source.")
    return owners, valid


def _context(card):
    if card.meta.get("schema_version") != CARD_SCHEMA_VERSION:
        raise StorageError("Migrate this Card before changing source scope.")
    anchor = (card.id or "").removeprefix("sabueso:small_molecule:")
    if not anchor.startswith("inchikey:") or not is_standard_inchikey(anchor[9:]):
        raise ArgumentError("A standard InChIKey molecule Card is required.")
    native = set()
    links = None
    for rel in card.relationships("same_as"):
        if rel["subject_ref"].startswith("sabio_rk.compound:"):
            from sabueso.mappings.sabio_compounds import supports_compound_identity

            if not supports_compound_identity(card, rel, anchor):
                raise StorageError("Unverified SABIO-RK compound identity.")
            native.add("SABIO-RK")
    for fact in card.source_assertion_store.to_list():
        if fact["field_path"] != "relationships.same_as":
            continue
        if (
            not _original(card, fact["id"], fact["field_path"])
            or fact["asserted_value"].get("object_ref") != anchor
        ):
            raise StorageError("Unverified molecular identity assertion.")
        source = fact["source"]["name"]
        if source == "BRENDA" or (fact.get("subject_ref") or "").startswith(
            "brenda.compound:"
        ):
            from sabueso.mappings.brenda import supports_compound_identity

            if not supports_compound_identity(fact, fact.get("subject_ref"), anchor):
                raise StorageError("Unverified BRENDA compound identity.")
        native.add(source)
        if source == "UniChem":
            current = linked_records(fact["asserted_value"])
            if links is not None and links != current:
                raise StorageError("Conflicting retained UniChem links.")
            links = current
    if not native:
        raise StorageError("No source supports this molecular anchor.")
    seen = set()
    for row in card.quality.get("enrichments", []):
        if row.get("data") != RULE:
            continue
        source = row["source"]
        ids = row.get("source_assertion_ids")
        names = row.get("requested_for")
        if (
            source not in SOURCES.values()
            or source in seen
            or not isinstance(ids, list)
            or bool(ids) != (row.get("status") == "added")
            or not isinstance(names, list)
            or not names
            or any(
                name not in CONCEPTS and name not in {"unichem", "chebi", "pubchem"}
                for name in names
            )
        ):
            raise StorageError("Invalid incremental molecular scope.")
        seen.add(source)
        for ident in ids:
            fact = card.source_assertion_store.get(ident)
            if not fact or fact["source"]["name"] != source:
                raise StorageError(
                    "Molecular scope cites missing or unrelated support."
                )
    return anchor, native, links


def plan(card, options):
    from .terms import TermsProfile

    owners, clients = _request(options)
    _, native, links = _context(card)
    requested = {key: True for key in SOURCES if key in owners}
    use = (card.quality.get("terms_profile") or {}).get("profile")
    profile = TermsProfile(use) if use else None
    rows = card.quality.get("enrichments", [])
    acquire, retained, blocked = {}, {}, {}
    for key, source in reversed(SOURCES.items()):
        if not owners.get(key):
            continue
        negative = any(
            r["source"] == source
            and r["status"] == "not_found"
            and r.get("data") in (None, RULE)
            for r in rows
        )
        if source in native or negative:
            retained[key] = ["added" if source in native else "not_found"]
        elif profile and not profile.admits(source):
            blocked[key] = profile.detail(source)
            continue
        else:
            acquire[key] = True
        if key != "unichem" and (
            key in acquire
            or any(r.get("data") == RULE and r["source"] == source for r in rows)
        ):
            owners["unichem"].update(owners[key])
    if "unichem" in blocked:
        for key in list(acquire):
            blocked[key] = blocked["unichem"]
            del acquire[key]
    if "unichem" in acquire and "unichem" in options and not clients["unichem"]:
        raise ArgumentError("This request needs UniChem to establish the record links.")
    acquire = {k: True for k in SOURCES if k in acquire}
    report = {
        "rule": RULE,
        "card_ref": card.pinned_ref(),
        "requested": requested,
        "acquire": acquire,
        "retained": retained,
        "blocked": blocked,
        "sources": [
            SOURCES[k]
            for k in acquire
            if k == "unichem"
            or (links is None and "unichem" in acquire)
            or (links and links.get(k))
        ],
    }
    if blocked:
        report["excluded"] = profile.record()["excluded"]
    return report, owners, clients


def _replace(tree, path, value):
    key, *rest = path
    if rest:
        child = tree.setdefault(key, {})
        _replace(child, rest, value)
        if not child:
            tree.pop(key)
    elif value is None:
        tree.pop(key, None)
    else:
        tree[key] = value


def _resolve(card, changed):
    """Re-select only touched fields with their remaining support, including conflicts."""
    paths = {
        f["field_path"]
        for f in changed
        if not f["field_path"].startswith("relationships.")
    }
    if not paths:
        return
    facts = [
        f for f in card.source_assertion_store.to_list() if f["field_path"] in paths
    ]
    ids = defaultdict(list)
    for f in facts:
        ids[f["field_path"]].append(f["id"])
    mapping = {
        "fields": {f["field_path"]: assertion_value(f) for f in facts},
        "source_assertions": facts,
        "field_source_assertions": ids,
    }
    anchor = card.id.split(":", 2)[2]
    subjects = {anchor} | {
        r["subject_ref"] for r in card.relationships("same_as", object_ref=anchor)
    }
    rebuilt = build_card_from_mapping(
        mapping,
        card_id=card.id,
        selection_rules=card.selection_rules,
        entity_subjects=subjects,
    )
    for field in paths:
        path = field.split(".")
        node = rebuilt.sections
        for part in path:
            node = node.get(part, {})
        _replace(card.sections, path, node or None)
    for kind in ("alternatives", "conflicts"):
        remaining = [
            r for r in card.quality.get(kind, []) if r["field"] not in paths
        ] + rebuilt.quality.get(kind, [])
        if remaining:
            card.quality[kind] = remaining
        else:
            card.quality.pop(kind, None)


def add_ligand_support(card, piece):
    """Add a ligand supplement to a detached member with the same verified key."""
    anchor, _, _ = _context(card)
    if card.id != piece.id or _context(piece)[0] != anchor:
        raise StorageError("A ligand supplement cannot change molecular identity.")
    facts = piece.source_assertion_store.to_list()
    for fact in facts:
        card.source_assertion_store.add(fact)
    for relation in piece.relationships("same_as"):
        card.relationship_store.add(relation)
    _resolve(card, facts)


def _read(key, anchor, links, clients):
    from sabueso.tools.card.small_molecule import (
        _clients,
        _expand_chebi,
        _expand_pubchem,
        _pubchem_client,
        single_molecule_card,
    )

    if key == "unichem":
        client = _clients(None, None, clients["unichem_client"])[2]
        response = client.compound(anchor[9:])
        return single_molecule_card(unichem=[response]), {"status": "added"}
    if links is None:
        return None, {
            "status": "not_queried",
            "detail": "No verified UniChem response.",
        }
    wanted = links[key]
    if not wanted:
        return None, {
            "status": "not_found",
            "detail": "UniChem lists no matching record.",
        }
    rows = []
    if key == "chebi":
        response = _expand_chebi(clients["chebi_client"], links, rows)
    elif key == "pubchem":
        response = _expand_pubchem(
            _pubchem_client(clients["pubchem_client"]), None, links, rows
        )
    else:
        client = _clients(clients["chembl_client"], None, None)[0]
        response = client.molecules(wanted)
        found = sorted(response.get("molecules") or {})
        rows.append(
            {
                "status": "added" if found else "not_found",
                "records": found,
                "missing": sorted(set(wanted) - set(found)),
            }
        )
    row = rows[0]
    if row["status"] != "added":
        return None, row
    piece = single_molecule_card(**{key: response})
    subjects = {r["subject_ref"] for r in piece.relationships("same_as")}
    if not subjects or not subjects.issubset({f"{key}:{i}" for i in wanted}):
        raise StorageError("Provider returned an unrequested molecular record.")
    return piece, row


def _append(card, report, owners, clients):
    rows = card.quality.setdefault("enrichments", [])
    anchor, _, links = _context(card)
    changed = []
    records = []
    for key, source in SOURCES.items():
        if key in report["blocked"]:
            row = {"status": "not_queried", "detail": report["blocked"][key]}
            piece = None
        elif key in report["acquire"]:
            try:
                piece, row = _read(key, anchor, links, clients)
            except RecordNotFoundError:
                piece, row = None, {"status": "not_found"}
            except ConnectorError as exc:
                piece, row = None, {"status": "error", "detail": str(exc)}
        else:
            continue
        facts = []
        if piece is not None:
            if piece.id != card.id:
                raise StorageError(
                    "The returned record has a different standard InChIKey."
                )
            for fact in piece.source_assertion_store.to_list():
                # The UniChem-only piece needs a key for standalone reading.
                # On enrichment keep the primary field support, as in one-shot acquisition.
                if (
                    key == "unichem"
                    and fact["field_path"] == "identifiers.inchikey"
                    and card.get("identifiers.inchikey")
                ):
                    continue
                if card.source_assertion_store.get(fact["id"]) is not None:
                    raise StorageError("A molecular source overlaps existing support.")
                card.source_assertion_store.add(fact)
                facts.append(fact)
            for relation in piece.relationships("same_as"):
                card.relationship_store.add(relation)
            if key == "unichem":
                links = _context(card)[2]
            changed.extend(facts)
        previous = {
            name
            for previous_row in rows
            if previous_row.get("data") == RULE and previous_row["source"] == source
            for name in previous_row["requested_for"]
        }
        rows[:] = [
            r for r in rows if not (r["source"] == source and r.get("data") == RULE)
        ]
        records.append(
            {
                **row,
                "source": source,
                "data": RULE,
                "requested_for": sorted(previous | owners[key]),
                "source_assertion_ids": [f["id"] for f in facts],
            }
        )
    rows.extend(records)
    if report["blocked"]:
        terms = card.quality["terms_profile"]
        terms["excluded"] = list(
            {
                r["source"]: r
                for r in [*terms.get("excluded", []), *report["excluded"]]
            }.values()
        )
    _resolve(card, changed)
    report_outcomes(records, subject=card.id)


def enrich(card, options):
    from .card_enrichment_sources import acquisition

    report, owners, clients = plan(card, options)
    result = deepcopy(card)
    result._acquisition_trace = None
    for row in result.quality.get("enrichments", []):
        if row.get("data") == RULE:
            key = next(k for k, s in SOURCES.items() if s == row["source"])
            if key in report["retained"]:
                row["requested_for"] = sorted(set(row["requested_for"]) | owners[key])
    if report["acquire"] or report["blocked"]:
        with acquisition(result, report):
            _append(result, report, owners, clients)
    return result


def prune(card, options):
    owners, args = _request(options, removing=True)
    _context(card)
    result = deepcopy(card)
    result._acquisition_trace = None
    removed = set()
    kept = []
    for row in result.quality.get("enrichments", []):
        if row.get("data") != RULE:
            kept.append(row)
            continue
        key = next(k for k, s in SOURCES.items() if s == row["source"])
        names = set(row["requested_for"])
        if args["profile"] == "identity@1" or key in owners[key]:
            names.clear()
        else:
            names -= owners[key]
        if names or key == "unichem":
            row["requested_for"] = sorted(names)
            kept.append(row)
        else:
            removed.update(row["source_assertion_ids"])
    for row in kept[:]:
        if row.get("data") == RULE and row["source"] == "UniChem":
            dependents = {
                v
                for r in kept
                if r.get("data") == RULE and r is not row
                for v in r["requested_for"]
            }
            names = dependents | ({"unichem"} & set(row["requested_for"]))
            if names:
                row["requested_for"] = sorted(names)
            else:
                kept.remove(row)
                removed.update(row["source_assertion_ids"])
    if kept:
        result.quality["enrichments"] = kept
    else:
        result.quality.pop("enrichments", None)
    if not removed:
        return result
    facts = result.source_assertion_store.to_list()
    result.source_assertion_store = SourceAssertionStore(
        [f for f in facts if f["id"] not in removed]
    )
    relations = []
    for rel in result.relationship_store.to_list():
        ids = rel["source_assertion_ids"]
        if removed.intersection(ids):
            if rel["predicate"] != "same_as":
                raise StorageError(
                    "Retained relationship depends on the removed source."
                )
            left = [i for i in ids if i not in removed]
            if not left:
                continue
            rel["source_assertion_ids"] = left
            if all(
                result.source_assertion_store.get(i)["source"]["name"] == "UniChem"
                for i in left
            ):
                rel["qualifiers"] = {}
        relations.append(rel)
    result.relationship_store = RelationshipStore(relations)
    _resolve(result, [f for f in facts if f["id"] in removed])
    _context(result)
    if _referenced(result._content(), removed):
        raise StorageError("A retained statement still depends on this source.")
    return result
