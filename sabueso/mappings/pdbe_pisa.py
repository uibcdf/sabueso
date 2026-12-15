"""Exact PISA report admission and source support for one PDB assembly."""

import re
from copy import deepcopy
from math import isfinite

from sabueso.core.errors import ConnectorError, StorageError
from sabueso.core.snapshot import canonical_json
from sabueso.core.source_assertion_store import make_source_assertion

SOURCE = "PDBePISA"
CONTACTS = (
    "hydrogen_bonds",
    "salt_bridges",
    "disulfide_bonds",
    "covalent_bonds",
    "other_bonds",
)


def _count(value):
    return type(value) is int and value >= 0


def _number(value):
    return type(value) is int or type(value) is float and isfinite(value)


def validate(payload, pdb_id, assembly_id, interface_id=None):
    """Check the identifiers and the parallel native contact arrays."""
    try:
        canonical_json(payload)
        if interface_id is None:
            if set(payload) != {pdb_id.lower()}:
                raise ValueError("PDB identifier differs")
            report = payload[pdb_id.lower()]
            assembly = report["assembly"]
            buried_area = assembly.get("buried_surface_area")
            # The endpoint is keyed by the outer ID. PISA-lite can repeat the
            # inner number across assemblies. Tile binding checks the copies.
            if (
                report["assembly_id"] != assembly_id
                or not re.fullmatch(r"[1-9][0-9]*", assembly["id"])
                or not _count(assembly["interface_count"])
                or not isinstance(report["pisa_version"], str)
                or not report["pisa_version"]
                or buried_area is not None
                and (not _number(buried_area) or buried_area < 0)
            ):
                raise ValueError("assembly identity, count or method version differs")
        else:
            if (
                payload["interface_id"] != interface_id
                or not _number(payload["interface_area"])
                or payload["interface_area"] < 0
                or not isinstance(payload["molecules"], list)
                or len(payload["molecules"]) != 2
                or any(
                    not isinstance(row.get("chain_id"), str) or not row["chain_id"]
                    for row in payload["molecules"]
                )
            ):
                raise ValueError("interface identity, area or participants differ")
            for kind in CONTACTS:
                count = payload["number_" + kind]
                contacts = payload[kind]
                if (
                    not _count(count)
                    or not isinstance(contacts, dict)
                    or "bond_distances" not in contacts
                    or any(
                        not isinstance(column, list) or len(column) != count
                        for column in contacts.values()
                    )
                    or any(
                        not _number(value) or value < 0
                        for value in contacts["bond_distances"]
                    )
                ):
                    raise ValueError(f"unaligned {kind} contact arrays")
    except (AttributeError, KeyError, StorageError, TypeError, ValueError) as exc:
        raise ConnectorError(f"Invalid PDBePISA response: {exc}.") from exc
    return payload


def report_assertion(record, pdb_id, assembly_id, index):
    """Bind the summary (zero) or a native numbered interface to its assembly."""
    subject = f"pdb_assembly:{pdb_id}:{assembly_id}"
    query = {"pdb_id": pdb_id, "assembly_id": assembly_id}
    kind = "assembly" if index == 0 else "interface"
    if index:
        query["interface_id"] = str(index)
    if (
        record.get("source") != SOURCE
        or record.get("kind") != kind
        or record.get("query") != query
    ):
        raise ConnectorError("PDBePISA records do not match the assembly capture.")
    raw = validate(record["record"], pdb_id, assembly_id, query.get("interface_id"))
    version = raw[pdb_id.lower()]["pisa_version"] if index == 0 else None
    if version != record.get("version"):
        raise ConnectorError("PDBePISA method version differs from its native record.")
    record_id = f"{pdb_id}:{assembly_id}" + (f":{index}" if index else "")
    claim = make_source_assertion(
        f"pdb_assembly.pisa_{kind}",
        deepcopy(raw),
        SOURCE,
        record_id,
        record["retrieved_at"],
        subject_ref=subject,
    )
    claim["source"]["version"] = version
    claim["source_metadata"] = {"record_path": [kind, record_id]}
    return claim


def assertions(records, pdb_id, assembly_id):
    """Attach only matching original report records to the assembly subject."""
    out = [
        report_assertion(record, pdb_id, assembly_id, index)
        for index, record in enumerate(records)
    ]
    if (
        not out
        or records[0]["record"][pdb_id.lower()]["assembly"]["interface_count"]
        != len(out) - 1
    ):
        raise ConnectorError(
            "PDBePISA report does not contain every declared interface."
        )
    return out
