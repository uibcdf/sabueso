"""Group AlphaFold DB prediction rows by their declared versioned entry."""

from collections import Counter, defaultdict
from copy import deepcopy

from sabueso.core.errors import ConnectorError
from sabueso.core.snapshot import canonical_json, digest
from sabueso.core.source_assertion_store import make_source_assertion

from .alphafold_context_v2 import range_basis

_LINKS = {
    "coordinates": "cifUrl",
    "bcif": "bcifUrl",
    "pdb": "pdbUrl",
    "pae": "paeDocUrl",
    "pae_image": "paeImageUrl",
    "plddt": "plddtDocUrl",
    "msa": "msaUrl",
}


def _composition(value):
    if not isinstance(value, list) or not value:
        raise ConnectorError("Invalid AlphaFold DB complex composition.")
    components = {}
    for row in value:
        if not isinstance(row, dict):
            raise ConnectorError("Invalid AlphaFold DB complex component.")
        kind, identifier, count = (
            row.get("identifierType"),
            row.get("identifier"),
            row.get("stoichiometry"),
        )
        if (
            not isinstance(kind, str)
            or not kind
            or not isinstance(identifier, str)
            or not identifier
            or type(count) is not int
            or count < 1
            or (kind, identifier) in components
        ):
            raise ConnectorError("Invalid AlphaFold DB complex component.")
        components[kind, identifier] = count
    return [
        {"identifier_type": kind, "identifier": identifier, "stoichiometry": count}
        for (kind, identifier), count in sorted(components.items())
    ]


def _consistent(rows, field, transform=lambda value: value):
    values = [transform(row[field]) for row in rows if row.get(field) is not None]
    conflict = bool(values) and any(value != values[0] for value in values[1:])
    return (values[0] if values and not conflict else None), conflict


def _candidate(source, identity, indexed_rows):
    model_id, version = identity
    rows = [row for _, row in indexed_rows]
    is_complex, ambiguous_kind = _consistent(rows, "isComplex")
    composition, ambiguous_composition = _consistent(
        rows, "complexComposition", _composition
    )
    occurrences, assertions = [], []
    has_conflict = ambiguous_kind or ambiguous_composition
    artifacts = {}
    for role, key in _LINKS.items():
        value, conflict = _consistent(rows, key)
        has_conflict |= conflict
        if value is not None:
            artifacts[role] = value
    for index, row in indexed_rows:
        assertion = make_source_assertion(
            "prediction.model_record",
            deepcopy(row),
            source["source"],
            model_id,
            source["retrieved_at"],
            subject_ref=f"alphafold:{model_id}",
        )
        assertion["source_metadata"] = {
            "query": dict(source["query"]),
            "record_path": [index],
            "model_version": version,
            "response_digest": source["response_digest"],
        }
        assertions.append(assertion)
        span = range_basis(row)
        has_conflict |= span["state"] == "conflicting_aliases"
        occurrences.append(
            {
                "chain_id": row.get("chainId"),
                "accession": row.get("uniprotAccession"),
                "reference_start": span["resolved_range"][0],
                "reference_end": span["resolved_range"][1],
                "source_assertion_id": assertion["id"],
            }
        )
    labels = [row["chain_id"] for row in occurrences if row["chain_id"]]
    has_conflict |= len(labels) != len(set(labels))
    occurrence_status = "acquired" if len(labels) == len(occurrences) else "partial"
    if is_complex:
        expected = {
            c["identifier"]: c["stoichiometry"]
            for c in composition or ()
            if c["identifier_type"] == "uniprotAccession"
        }
        observed = Counter(row["accession"] for row in occurrences if row["accession"])
        if expected and any(observed[key] > count for key, count in expected.items()):
            has_conflict = True
        if (
            composition
            and len(expected) == len(composition)
            and observed.keys() - expected.keys()
        ):
            has_conflict = True
        if (
            not composition
            or sum(c["stoichiometry"] for c in composition) != len(labels)
            or any(observed[key] != count for key, count in expected.items())
        ):
            occurrence_status = "partial"
    return {
        "model_id": model_id,
        "version": version,
        "is_complex": is_complex,
        "chain_occurrences": occurrences,
        "chain_occurrences_status": "conflicting"
        if has_conflict
        else occurrence_status,
        "composition": composition,
        "artifacts": artifacts,
        "source_assertions": assertions,
    }


def prediction_candidates(source):
    response = source["record"]
    source = {**source, "response_digest": digest(canonical_json(response))}
    expanded = source["query"].get("include_complexes", False)
    groups = defaultdict(list)
    for index, row in enumerate(response):
        model_id = row.get("entryId") or row.get("modelEntityId")
        version = row.get("latestVersion")
        flag = row.get("isComplex")
        if (
            not isinstance(model_id, str)
            or not model_id
            or (flag is not None and type(flag) is not bool)
            or (version is not None and (type(version) is not int or version < 1))
            or (flag is True and version is None)
            or (row.get("chainId") is not None and not isinstance(row["chainId"], str))
        ):
            raise ConnectorError(
                "AlphaFold DB model identity or chain row is malformed."
            )
        if expanded or flag is not True:
            groups[model_id, version].append((index, row))
    models = [_candidate(source, key, rows) for key, rows in groups.items()]
    if not expanded:
        status = "not_requested"
    elif any(model["is_complex"] is True for model in models):
        status = "acquired"
    else:
        status = (
            "absent"
            if all(model["is_complex"] is False for model in models)
            else "unavailable"
        )
    return {
        "accession": source["query"]["accession"],
        "complexes_status": status,
        "models": models,
    }
