"""Literal Foldseek web interface assignments and conservative identifier hints."""

import re
from copy import deepcopy

from sabueso.core.errors import ConnectorError
from sabueso.core.source_assertion_store import make_source_assertion

SOURCE = "Foldseek"
RULE = "foldseek_interface_reading@1"
MAX_ROWS = 20000
# The web app describes an optional pair plus a side. A side is a literal
# label and need not name an author chain or a symmetry operator.
_SUFFIX = r"(?:_([A-Za-z0-9-]+)(?:_([A-Za-z0-9-]+)_([A-Za-z0-9-]+))?)?"
_FILE = r"(?:\.(?:cif|pdb)(?:\.gz)?)?"
_PDB = re.compile(
    r"(?:([0-9]+DI)_)?([1-9][a-z0-9]{3})(?:-assembly([1-9][0-9]*))?" + _FILE + _SUFFIX,
    re.I | re.ASCII,
)
_AF = re.compile(
    r"(AF-[A-Z0-9]+(?:-F[1-9][0-9]*)?)-model_v([1-9][0-9]*)" + _FILE + _SUFFIX
)


def _label(value):
    return isinstance(value, str) and value.isprintable() and bool(value.strip())


def _assertion(field, row, key, version, at=None):
    fact = make_source_assertion(field, deepcopy(row), SOURCE, key, at)
    if version is not None:
        fact["source"]["version"] = version
    return fact


def map_catalog(native, receipt):
    rows = native.get("databases")
    if not isinstance(rows, list):
        raise ConnectorError("Missing Foldseek databases array.")
    databases = []
    assertions = []
    paths = set()
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or type(row.get("interface")) is not bool:
            raise ConnectorError("Missing or invalid Foldseek interface flag.")
        if not row["interface"]:
            continue
        if (
            not all(_label(row.get(k)) for k in ("path", "name", "status"))
            or row["path"] in paths
            or (row.get("version") is not None and not isinstance(row["version"], str))
            or any(
                k in row and type(row[k]) is not bool
                for k in ("default", "complex", "clustered")
            )
        ):
            raise ConnectorError("Invalid or repeated Foldseek interface database.")
        paths.add(row["path"])
        key = f"{receipt['sha256']}:{i}"
        fact = _assertion(
            "interfaces.search_database",
            row,
            key,
            row.get("version"),
            receipt["retrieved_at"],
        )
        assertions.append(fact)
        item = deepcopy(row)
        clustered = row.get("clustered")
        basis = "provider_flag" if clustered is not None else None
        if clustered is None and re.search(r"\bclustered\b", row["name"], re.I):
            clustered, basis = True, "provider_name"
        item.update(
            snapshot_id=key,
            row_index=i,
            available=row["status"] == "COMPLETE",
            clustered=clustered,
            clustering_basis=basis,
            source_assertion_ids=[fact["id"]],
        )
        databases.append(item)
    return {"databases": databases, "source_assertions": assertions, "rule": RULE}


def _suffix(first, second, side):
    if second is None:
        return {"chain_label": first}
    return {"pair_labels": [first, second], "side_label": side}


def _link(db, target):
    """Read explicit identifier parts without assigning an operator or copy."""
    token = target.split(maxsplit=1)[0]
    if db == "pdb_interface" and (hit := _PDB.fullmatch(token)):
        cluster, pdb, assembly, *labels = hit.groups()
        return {
            "kind": "pdb",
            "pdb_id": pdb.upper(),
            "assembly_id": assembly,
            "cluster_label": cluster,
            **_suffix(*labels),
            "operator": None,
            "copy": None,
            "status": "assembly_label" if assembly else "ambiguous_assembly",
        }
    if db == "afdb_homodimer_interface" and (hit := _AF.fullmatch(token)):
        model, version, *labels = hit.groups()
        return {
            "kind": "prediction",
            "model_id": model,
            "version": version,
            **_suffix(*labels),
            "status": "model_label",
        }
    return {"status": "unmapped"}


def _side(row, query):
    prefix = "q" if query else "db"
    return {
        "identifier": row.get("query" if query else "target"),
        "interface_tm_score": row.get("complexqtm" if query else "complexttm"),
        "coverage": row.get("qcov" if query else "tcov"),
        "start": row.get(prefix + "StartPos"),
        "end": row.get(prefix + "EndPos"),
        "length": row.get(prefix + "Len"),
        "alignment": row.get(prefix + "Aln"),
    }


def _alignment(row, db, identity, indices):
    if not isinstance(row, dict) or not all(
        _label(row.get(k)) for k in ("query", "target")
    ):
        raise ConnectorError("Missing Foldseek query or target identifier.")
    for name in (
        "complexid",
        "qStartPos",
        "qEndPos",
        "dbStartPos",
        "dbEndPos",
        "qLen",
        "dbLen",
        "rank",
        "targetKey",
    ):
        if row.get(name) is not None and type(row[name]) is not int:
            raise ConnectorError(f"Invalid Foldseek {name}.")
    for name in ("complexqtm", "complexttm", "qcov", "tcov", "interfacelddt"):
        if row.get(name) is not None and type(row[name]) not in (int, float):
            raise ConnectorError(f"Invalid Foldseek {name}.")
    for name in ("qAln", "dbAln"):
        if row.get(name) is not None and not isinstance(row[name], str):
            raise ConnectorError(f"Invalid Foldseek {name}.")
    key = identity + ":" + ":".join(map(str, indices))
    fact = _assertion("interfaces.search_alignment", row, key, None)
    return {
        "indices": list(indices),
        "rank": row.get("rank"),
        "assignment_id": row.get("complexid"),
        "query": _side(row, True),
        "target": _side(row, False),
        "interface_lddt": row.get("interfacelddt"),
        "target_link": _link(db, row["target"]),
        "source_assertion_ids": [fact["id"]],
    }, fact


def _truncated(record):
    flag = record.get("truncated", False)
    if not isinstance(flag, bool):
        raise ConnectorError("Expected a Boolean Foldseek truncation flag.")
    return flag


def map_results(native, catalog, identity):
    if native.get("type") != "interfacesearch":
        raise ConnectorError("Expected Foldseek interfacesearch JSON.")
    groups = native.get("results")
    queries = native.get("queries")
    if (
        not isinstance(groups, list)
        or not isinstance(queries, list)
        or any(not isinstance(q, dict) or not _label(q.get("header")) for q in queries)
    ):
        raise ConnectorError("Invalid Foldseek result envelope.")
    index = {r["path"]: r for r in catalog["databases"]}
    seen = set()
    results = []
    assertions = []
    truncated = _truncated(native)
    incomplete = envelope_incomplete = (
        not groups
        or not queries
        or native.get("status", "COMPLETE") != "COMPLETE"
        or truncated
    )
    for i, group in enumerate(groups):
        path = group.get("db") if isinstance(group, dict) else None
        if not _label(path) or path not in index or path in seen:
            raise ConnectorError(
                "Unknown or repeated interface database in Foldseek result."
            )
        seen.add(path)
        db = index[path]
        if group.get("version") is not None and group["version"] != db.get("version"):
            raise ConnectorError(
                "Foldseek database version differs from the catalogue."
            )
        rows = group.get("alignments")
        truncated = _truncated(group)
        partial = (
            not db["available"]
            or rows is None
            or group.get("status", "COMPLETE") != "COMPLETE"
            or truncated
            or envelope_incomplete
        )
        if rows is not None and not isinstance(rows, list):
            raise ConnectorError("Invalid Foldseek alignment groups.")
        hits = []
        for j, block in enumerate(rows or []):
            if not isinstance(block, list):
                raise ConnectorError("Expected nested Foldseek alignment arrays.")
            for k, row in enumerate(block):
                if len(assertions) >= MAX_ROWS:
                    raise ConnectorError("Too many Foldseek interface alignments.")
                hit, fact = _alignment(row, path, identity, (i, j, k))
                assertions.append(fact)
                hits.append(hit)
        incomplete |= partial
        results.append(
            {
                "database": path,
                "snapshot_id": db["snapshot_id"],
                "version": db.get("version"),
                "clustered": db["clustered"],
                "catalog_assertion_ids": list(db["source_assertion_ids"]),
                "status": "incomplete"
                if partial
                else "matches"
                if hits
                else "no_matches",
                "alignments": hits,
            }
        )
    return {
        "rule": RULE,
        "status": "incomplete"
        if incomplete
        else "matches"
        if assertions
        else "no_matches",
        "results": results,
        "source_assertions": assertions,
        "coverage_complete": None,
    }
