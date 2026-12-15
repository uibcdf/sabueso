"""ROAD site declarations on their original PDB axes, without sequence projection."""

import math
import re
from copy import deepcopy

from sabueso.core.errors import ConnectorError
from sabueso.core.quantities import LENGTH_UNIT, quantity_node
from sabueso.core.snapshot import canonical_json, digest
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.mappings.uniprot_isoforms import BASE

SOURCE = "ROAD"
FIELD = "annotations.road_sites"
REVISION = "7b22ebc2abc6b7cf2fbeea1a1a17f1178deca9d8"
SHA256 = "0e00f783bf989c560076e3dd341e4190b9d11ab5416806c6fedd9e2bef34f7bb"
N_SITES = 27164
COLUMNS = (
    "ID",
    "source_pdb",
    "ligand_code",
    "binding_site",
    "functional_site_res",
    "site_category",
    "min_dist",
    "median_dist",
    "avg_dist",
    "nearby_ions",
    "uniprot_ac",
    "protein_name_uniprot",
    "protein_name_pdb",
    "chains_in_site",
    "organism",
    "pdb_resolution",
    "n_chains",
    "total_aa",
    "cath_superfamily",
    "ec_number",
    "ec_source",
)
LENGTHS = {
    "minimum_distance": "min_dist",
    "median_distance": "median_dist",
    "mean_distance": "avg_dist",
    "resolution": "pdb_resolution",
}


def query_for(accession):
    if not isinstance(accession, str) or not re.fullmatch(
        BASE + r"(?:-[1-9][0-9]*)?", accession
    ):
        raise ConnectorError("ROAD requires an exact UniProt accession or isoform.")
    return {"accession": accession, "table": "nonredundant_sites_annotated_enriched"}


def _residue(token):
    match = re.fullmatch(r"([a-zA-Z0-9-]+)\.(-?[0-9]+)([a-zA-Z]?)", token)
    if not match:
        raise ConnectorError(f"Unsupported ROAD residue token {token!r}.")
    return {
        "chain": match[1],
        "number": int(match[2]),
        "insertion_code": match[3] or None,
    }


def _component(token):
    position, _, code = token.partition(":")
    if not re.fullmatch("[A-Z0-9]+", code):
        raise ConnectorError("Invalid ROAD component identifier.")
    return {**_residue(position), "comp_id": code}


def _length(value):
    try:
        amount = float(value)
    except (ValueError, OverflowError) as error:
        raise ConnectorError("Invalid ROAD length.") from error
    if not math.isfinite(amount) or amount < 0:
        raise ConnectorError("Invalid ROAD length.")
    return quantity_node(amount, LENGTH_UNIT)


def site_value(row, accession):
    """Keep generated chain names, insertion codes and both sets of residues."""
    if (
        not isinstance(row, dict)
        or set(row) != set(COLUMNS)
        or not all(isinstance(v, str) for v in row.values())
    ):
        raise ConnectorError("Expected one native ROAD site row.")
    pdb = row["source_pdb"]
    instance = row["ligand_code"].replace(".", "").replace(":", "")
    if (
        row["uniprot_ac"] != accession
        or not re.fullmatch("[0-9][A-Z0-9]{3}", pdb)
        or row["ID"] != f"{pdb}_{instance}"
        or row["site_category"] not in {"allosteric", "orthosteric"}
    ):
        raise ConnectorError(
            "ROAD site identity or class differs from its declared scope."
        )
    binding = [_residue(v) for v in row["binding_site"].split(";")]
    if set(row["chains_in_site"].split(";")) != {r["chain"] for r in binding}:
        raise ConnectorError("ROAD site and chain inventory disagree.")
    # Missing functional annotations never authorize inference from a distance.
    functional = row["functional_site_res"]
    return {
        "site_id": row["ID"],
        "pdb_id": pdb,
        "ligand": _component(row["ligand_code"]),
        "binding_residues": binding,
        "functional_residues": [_residue(v) for v in functional.split(";")]
        if functional
        else [],
        "nearby_ions": [_component(v) for v in row["nearby_ions"].split(";")]
        if row["nearby_ions"]
        else [],
        "numbering": "road_pdb",
        "site_category": row["site_category"],
        **{
            key: _length(row[col]) if row[col] else None for key, col in LENGTHS.items()
        },
    }


def selection_hash(rows, indices):
    return digest(canonical_json([indices, rows]))


def map_sites(envelope):
    """Map each native row to an independently cited protein annotation."""
    query = envelope.get("query") if isinstance(envelope, dict) else None
    if (
        not isinstance(query, dict)
        or query != query_for(query.get("accession"))
        or envelope.get("source") != SOURCE
        or envelope.get("kind") != "sites"
        or envelope.get("version") != REVISION
        or envelope.get("checksum") != SHA256
        or envelope.get("truncated") is not False
    ):
        raise ConnectorError("Expected a release-bound ROAD site selection.")
    rows, indices = envelope.get("record"), envelope.get("row_indices")
    if (
        not isinstance(rows, list)
        or not isinstance(indices, list)
        or len(indices) != len(rows)
        or not all(type(i) is int and 0 <= i < N_SITES for i in indices)
        or indices != sorted(set(indices))
        or envelope.get("selection_hash") != selection_hash(rows, indices)
    ):
        raise ConnectorError("The ROAD site selection differs from the original rows.")
    accession = query["accession"]
    assertions = []
    seen = set()
    for index, row in zip(indices, rows):
        site = site_value(row, accession)
        if row["ID"] in seen:
            raise ConnectorError("Repeated ROAD site identifier.")
        seen.add(row["ID"])
        fact = make_source_assertion(
            FIELD,
            deepcopy(row),
            SOURCE,
            row["ID"],
            envelope.get("retrieved_at"),
            subject_ref=f"uniprot:{accession}",
        )
        fact["normalized_value"] = site
        fact["source"]["version"] = REVISION
        fact["source_metadata"] = {
            "rule": "road_nonredundant_site@1",
            "table_sha256": SHA256,
            "row_index": index,
        }
        assertions.append(fact)
    return {
        "fields": {FIELD: [a["normalized_value"] for a in assertions]}
        if assertions
        else {},
        "field_source_assertions": {FIELD: [a["id"] for a in assertions]}
        if assertions
        else {},
        "source_assertions": assertions,
        "relationships": [],
    }
