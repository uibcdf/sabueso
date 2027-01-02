"""Read native RCSB assemblies from their retained entry revision."""

import re
from collections import Counter

from sabueso.core.errors import (
    ArgumentError,
    RecordNotFoundError,
    ResolverError,
    StorageError,
)
from sabueso.core.relationship_store import make_relationship
from sabueso.core.snapshot import canonical_json
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.core.tile import ASSEMBLY_FORMAT, ASSEMBLY_ID, Tile


def _declarations(rows):
    if not isinstance(rows, list):
        return
    for position, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        identifiers = row.get("rcsb_assembly_container_identifiers")
        assembly_id = (
            identifiers.get("assembly_id") if isinstance(identifiers, dict) else None
        )
        if isinstance(assembly_id, str) and re.fullmatch(ASSEMBLY_ID, assembly_id):
            yield position, assembly_id, row


def _ref(accession, assembly_id):
    return f"pdb_assembly:{accession}:{assembly_id}"


def _unique_declarations(rows):
    declarations = list(_declarations(rows))
    counts = Counter(assembly_id for _, assembly_id, _ in declarations)
    return [row for row in declarations if counts[row[1]] == 1]


def assembly_references(accession, rows):
    """List independently addressable assembly declarations in source order."""
    return [
        _ref(accession, assembly_id) for _, assembly_id, _ in _unique_declarations(rows)
    ]


def assembly_links(accession, revision, field):
    """Link only independently addressable declarations, in native order."""
    return [
        make_relationship(
            f"pdb:{accession}",
            "has_assembly",
            _ref(accession, assembly_id),
            {
                "assembly_id": assembly_id,
                "entry_revision": revision,
                "record_path": ["assemblies", position],
            },
            field["source_assertion_ids"],
        )
        for position, assembly_id, _ in _unique_declarations(field["value"])
    ]


def assembly_tile(entry, assembly_id):
    from sabueso.tools.db._rcsb_entry import revision

    if entry.kind != "pdb_entry":
        raise ArgumentError("Open a PDB entry Tile before selecting its assembly.")
    document = entry.to_dict()
    graph = document["source_records"][0]
    accession = graph["record"]["rcsb_id"]
    declared_revision = revision(graph["record"].get("rcsb_accession_info"))
    if (
        graph["source"] != "RCSB PDB"
        or graph["query"]["pdb_id"] != accession
        or entry.subject_ref != f"pdb:{accession}"
        or entry.revision != (list(declared_revision) if declared_revision else None)
    ):
        raise StorageError("The assembly source does not match its retained entry.")
    declarations = graph["record"].get("assemblies")
    field = document["fields"].get("assemblies")
    if (field is not None or declarations) and (
        field is None or canonical_json(field["value"]) != canonical_json(declarations)
    ):
        raise StorageError("The assembly field disagrees with its retained source.")
    matches = [
        (position, row)
        for position, ident, row in _declarations(declarations)
        if ident == assembly_id
    ]
    if not matches:
        raise RecordNotFoundError(
            f"The captured entry holds no assembly {assembly_id}."
        )
    if len(matches) != 1:
        raise ResolverError(f"The assembly {assembly_id} is ambiguous in this capture.")
    position, native = matches[0]
    subject = _ref(accession, assembly_id)
    parent = entry.pinned_ref()
    assertion = make_source_assertion(
        "pdb_assembly.declaration",
        native,
        graph["source"],
        accession,
        graph["retrieved_at"],
        subject_ref=subject,
    )
    assertion["source_metadata"] = {
        "record_path": ["assemblies", position],
        "entry_revision": entry.revision,
        "entry_tile_ref": parent,
    }
    fields = {"declaration": native}
    for key, name in (
        ("pdbx_struct_assembly_gen", "generators"),
        ("pdbx_struct_oper_list", "operators"),
    ):
        if key in native:
            fields[name] = native[key]
    return Tile(
        {
            "format": ASSEMBLY_FORMAT,
            "id": f"sabueso:tile/pdb_assembly/{subject}",
            "subject_ref": subject,
            "revision": entry.revision,
            "entry_tile_ref": parent,
            "fields": {
                name: {"value": value, "source_assertion_ids": [assertion["id"]]}
                for name, value in fields.items()
            },
            "source_assertions": [assertion],
            "relationships": [],
        }
    )
