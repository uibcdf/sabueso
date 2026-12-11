"""Read the support of captured field declarations (MolI/sabueso#172)."""

import re
from collections import Counter
from copy import deepcopy

from .article_metadata import IDENTIFIER
from .entities import _subject_ref
from .errors import ArgumentError
from .knowledge_state import KNOWLEDGE_STATE_RULE
from .ligand_site_scope import matching
from .molecular_properties import _coverage, _missing
from .relationship_store import make_derivation
from .snapshot import canonical_json

RULE = "annotation_support@1"
# A bounded interpretation of UniProt's ECO attributions, documented in
# docs/content/user/sites_and_interfaces.md. Keep unlisted codes literal.
ECO_RULE = "annotation_eco_basis@1"
ECO_BASIS = {
    "ECO:0000256": "automatic",
    "ECO:0000269": "experimental",
    "ECO:0000250": "inference",
    "ECO:0000255": "inference",
    "ECO:0000305": "inference",
}


def validate_path(path):
    if (
        not isinstance(path, str)
        or "." not in path
        or any(not p or p != p.strip() for p in path.split("."))
    ):
        raise ArgumentError("Supply a complete Card field path.", argument="field_path")
    return path


def _publication(value):
    if isinstance(value, str) and IDENTIFIER.fullmatch(value):
        return value.lower() if value.startswith("doi:") else value
    return None


def _key(source, identifier):
    """Use only recognized namespaces. A local Ref. number has no global key."""
    if not isinstance(source, str) or not isinstance(identifier, str):
        return None
    if source in ("PubMed", "DOI"):
        return _publication(f"{source.lower()}:{identifier}")
    if source == "ARBA" and re.fullmatch(r"ARBA[0-9]{8}", identifier):
        return f"ARBA:{identifier}"
    if source == "UniRule" and re.fullmatch(r"UR[0-9]{9}", identifier):
        return f"UniRule:{identifier}"
    if source == "PROSITE-ProRule" and re.fullmatch(r"PRU[0-9]{5}", identifier):
        return f"PROSITE-ProRule:{identifier}"
    if source == "UniProtKB":
        from sabueso.resolver.entity_resolver import UNIPROT_ACCESSION

        if UNIPROT_ACCESSION.fullmatch(identifier):
            return f"uniprot:{identifier}"
    return None


def _summary(rows):
    known = {row["basis"] for row in rows} - {"unknown"}
    basis = "mixed" if len(known) > 1 else next(iter(known), "unknown")
    states = {row["support_status"] for row in rows}
    if not states:
        status = "missing"
    elif len(states) == 1:
        status = next(iter(states))
    else:
        status = "partial"
    return {
        "basis": basis,
        "support_status": status,
        "dependency_keys": sorted({k for r in rows for k in r["dependency_keys"]}),
    }


def _assertion(row, pin):
    metadata = row.get("source_metadata")
    metadata = metadata if isinstance(metadata, dict) else {}
    eco = metadata.get("eco")
    evidence = []
    # Keep malformed or unrecognized metadata inspectable without classifying it.
    for native in eco if isinstance(eco, list) else ([] if eco is None else [eco]):
        item = native if isinstance(eco, list) and isinstance(native, dict) else {}
        code = item.get("code")
        basis = ECO_BASIS.get(code, "unknown") if isinstance(code, str) else "unknown"
        key = _key(item.get("source"), item.get("id"))
        evidence.append(
            {
                "native": native,
                "basis": basis,
                "support_status": "unknown" if basis == "unknown" else "classified",
                "dependency_keys": [key] if key else [],
            }
        )
    summary = _summary(evidence)
    if row.get("source") == "Literature":
        key = _publication(row.get("record"))
        if key:
            summary["dependency_keys"] = sorted(set(summary["dependency_keys"]) | {key})
    return {
        **row,
        "source_assertion_ref": f"{pin}#{row['id']}",
        "molecule": metadata.get("molecule"),
        "evidence": evidence,
        **summary,
    }


def _references(value, *, in_ids=False):
    """Read nested assertion IDs in selections, alternatives and conflicts."""
    if isinstance(value, str) and in_ids:
        yield value
    elif isinstance(value, list):
        for part in value:
            yield from _references(part, in_ids=in_ids)
    elif isinstance(value, dict):
        for key, part in value.items():
            yield from _references(part, in_ids=key == "source_assertion_ids")


def annotation_support(card, field_path):
    """Project only linked, matching statements onto the selected values."""
    path = validate_path(field_path)
    node = card.get(path)
    if node is not None and (not isinstance(node, dict) or "value" not in node):
        raise ArgumentError(
            "Expected a field node, not its contents.", argument="field_path"
        )
    node = node or {}
    pin = card.pinned_ref()
    coverage = _coverage(card, (path,))

    def quality(name):
        return [
            r
            for r in card.quality.get(name) or []
            if str(r.get("field")).removesuffix(".value") == path
        ]

    conflicts, alternatives = quality("conflicts"), quality("alternatives")
    ids = set(_references(node.get("source_assertion_ids"), in_ids=True))
    ids.update(_references(conflicts + alternatives))
    ids.update(
        a["id"]
        for a in card.source_assertion_store.to_list()
        if a.get("field_path") == path
    )
    records = {
        r["id"]: _assertion(r, pin)
        for r in card.explain(sorted(ids), skip_digestion=True)
    }
    gaps = [
        {"reason": "missing_source_assertion", "id": ref}
        for ref, record in records.items()
        if not record["found"]
    ]
    values = node.get("value")
    if not isinstance(values, list):
        values = [] if values is None else [values]
    subject = _subject_ref(card)
    used = set()
    declarations = []
    multiplicity = Counter(map(canonical_json, values))
    for index, value in enumerate(values):
        matches, problems = matching(card, node, path, value, subject)
        if not subject:
            matches, problems = [], ["unknown_subject"]
        # The field stores a flat set of assertion IDs. Equal normalized
        # strings cannot identify which scoped assertion belongs to which index.
        if len(matches) > 1 and multiplicity[canonical_json(value)] > 1:
            gaps.append(
                {
                    "reason": "ambiguous_occurrence",
                    "index": index,
                    "candidate_ids": [m["id"] for m in matches],
                }
            )
            matches = []
        elif not matches and not problems:
            problems = ["no_matching_source_assertion"]
        gaps.extend({"reason": reason, "index": index} for reason in problems)
        rows = [records[m["id"]] for m in matches]
        used.update(m["id"] for m in matches)
        declarations.append(
            {
                "index": index,
                "value": value,
                "source_assertions": rows,
                "molecules": [r["molecule"] for r in rows],
                **_summary(rows),
            }
        )

    if conflicts:
        status = "conflicting"
    elif gaps:
        status = "partial" if used else "unavailable"
    elif declarations:
        status = "partial" if any(r["state"] != "known" for r in coverage) else "known"
    else:
        status = _missing(coverage, (path,), collection=True).status
    return deepcopy(
        {
            "card_ref": pin,
            "field_path": path,
            "status": status,
            "coverage": coverage,
            "declarations": declarations,
            "other_assertions": [r for ref, r in records.items() if ref not in used],
            "conflicts": conflicts,
            "alternatives": alternatives,
            "gaps": gaps,
            "rule": make_derivation(
                RULE,
                inputs=[pin],
                parameters={
                    "field_path": path,
                    "eco_rule": ECO_RULE,
                    "eco_basis": ECO_BASIS,
                    "knowledge_state_rule": KNOWLEDGE_STATE_RULE,
                },
            ),
        }
    )
