"""Bind a supplied native system to the deposited label sequence, before projection."""

from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from sabueso.tools.db.rcsb import _read_coordinate_reference

from . import molecular_query_native as native
from .construct_segments import Unsupported, ranges
from .errors import ArgumentError, ConnectorError


def deposited_groups(atoms, by_id, tile):
    """Collect active native group locators without assuming a UniProt axis."""
    labels = {
        row["asym_id"]
        for entity in tile.inventory["entities"]
        if entity["kind"] == "polymer"
        for row in entity["instances"]
    }
    groups = defaultdict(set)
    for atom, group, molecule, chain in zip(
        atoms["atom_id"],
        atoms["group_index"],
        atoms["molecule_index"],
        atoms["chain_index"],
        strict=True,
    ):
        row = by_id[str(atom)]
        label = row["label_asym_id"]
        if label in labels:
            groups[label].add(
                (
                    str(row["label_entity_id"]),
                    row["auth_asym_id"],
                    str(row["label_seq_id"]),
                    row["label_comp_id"],
                    group,
                    molecule,
                    chain,
                )
            )
    return groups


def _chain_groups(chain, groups, scheme, positions):
    if chain["scheme"]["status"] != "acquired":
        raise Unsupported("coordinate_scheme_unverified")
    observed = {
        int(row["seq_id"]): row["mon_id"]
        for row in scheme
        if row.get("pdb_mon_id") not in (None, "", ".", "?")
    }
    bound = {}
    for entity, author, seq_id, residue, group, molecule, index in groups:
        if (
            entity != chain["entity_id"]
            or [author] != chain["auth_asym_ids"]
            or not seq_id.isdecimal()
            or observed.get(int(seq_id)) != residue
        ):
            raise Unsupported("coordinate_scheme_mismatch", "conflicting")
        q = int(seq_id)
        if q in bound or None in (group, molecule, index):
            raise Unsupported("ambiguous_coordinate_group", "ambiguous")
        bound[q] = {
            "construct_position": q,
            "reference_position": positions.get(q),
            "group_index": int(group),
            "molecule_index": int(molecule),
            "chain_index": int(index),
        }
    if bound.keys() != observed.keys():
        raise Unsupported("coordinate_coverage_mismatch", "conflicting")
    if not bound:
        raise Unsupported("no_observed_groups")
    if len({row["group_index"] for row in bound.values()}) != len(bound):
        raise Unsupported("repeated_group_index", "ambiguous")
    return {
        "status": "verified",
        "groups": [bound[q] for q in sorted(bound)],
        "observed_reference_ranges": ranges(
            r for q, r in positions.items() if q in bound
        ),
        "unobserved_reference_ranges": ranges(
            r for q, r in positions.items() if q not in bound
        ),
    }


def check_coordinates(report, tile, system, source, mappings):
    """Report the whole-file check and each individual chain check separately."""
    path = Path(source)
    if not path.name.lower().endswith(".bcif.gz") or not path.is_file():
        raise ArgumentError(
            "Supply the original local .bcif.gz file.", argument="coordinate_source"
        )
    scope = native.NativeScope(system, "all", capture_groups=False)
    result = report["coordinates"]
    try:
        raw = _read_coordinate_reference(path)
        result["sha256"] = sha256(raw).hexdigest()
        groups, reason = native.captured_coordinate_bindings(
            scope, system, raw, (tile,), capture_groups=True, construct_axis=True
        )
    except (OSError, ConnectorError, ValueError, KeyError, IndexError):
        reason = "coordinate_reference_unreadable"
    if reason:
        result.update(
            status="conflicting" if "mismatch" in reason else "unresolved",
            reason=reason,
        )
        for chain in report["chains"]:
            chain["coordinates"] = dict(result)
        return
    result["status"] = "verified"
    project_groups(report, tile, groups, mappings)


def project_groups(report, tile, groups, mappings):
    """Join a verified native atom scope to the per-chain declarations."""
    schemes = defaultdict(list)
    for row in (
        tile.source_entry()
        .sources[1]["record"]["categories"]
        .get("pdbx_poly_seq_scheme", ())
    ):
        schemes[row["asym_id"]].append(row)
    for chain in report["chains"]:
        label = chain["label_asym_id"]
        if label not in mappings:
            chain["coordinates"] = {
                "status": "unresolved",
                "reason": "construct_unverified",
            }
            continue
        try:
            chain["coordinates"] = _chain_groups(
                chain, groups[label], schemes[label], mappings[label]
            )
        except Unsupported as exc:
            chain["coordinates"] = {"status": exc.status, "reason": exc.reason}
