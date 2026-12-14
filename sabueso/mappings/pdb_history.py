"""Reference segments stated in one verified, coordinate-free PDBML revision."""

import re
from copy import deepcopy

from sabueso.core.errors import ConnectorError
from sabueso.core.snapshot import canonical_json
from sabueso.core.source_assertion_store import make_source_assertion


def _text(row, key):
    value = row.get(key)
    if value is None or value in ("", ".", "?"):
        return None
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ConnectorError(f"Invalid PDBML reference field {key}.")
    return value


def _indexed(record, category, key):
    """The identifiers are local join keys in this file."""
    rows = {}
    for index, row in enumerate(record.get(category, ())):
        identifier = _text(row, key)
        if identifier is None or identifier in rows:
            raise ConnectorError(f"Missing or repeated {category}.{key} in PDBML.")
        rows[identifier] = (index, row)
    return rows


def _statement(entry, category, index, row):
    fact = make_source_assertion(
        "pdb_entry.reference_segments." + category,
        deepcopy(row),
        entry["source"],
        entry["query"]["pdb_id"],
        entry["retrieved_at"],
    )
    fact["source"]["version"] = entry["version"]
    fact["source_metadata"] = {
        "entry_revision": entry["version"],
        "revision_date": entry["history"][-1]["revision_date"],
        "url": entry["url"],
        "document_sha256": entry["sha256"],
        "xml_sha256": entry["xml_sha256"],
        "record_path": [category, index],
    }
    return fact


def _segment(parent, row):
    """Keep the entity, author and database numbering systems independent."""
    value = {
        "entity_id": _text(parent, "entity_id"),
        "pdbx_strand_id": _text(row, "pdbx_strand_id"),
    }
    if None in value.values():
        return None
    for axis in ("seq_align", "db_align"):
        for end in ("beg", "end"):
            key = f"{axis}_{end}"
            number = _text(row, key)
            if number is None:
                return None
            if not re.fullmatch(r"[+-]?[0-9]{1,10}", number):
                raise ConnectorError(f"Invalid PDBML alignment endpoint {key}.")
            value[key] = int(number)
            insertion = f"pdbx_{key}_ins_code"
            if row.get(insertion) == "?":
                return None
            value[insertion] = _text(row, insertion)
        if value[axis + "_beg"] > value[axis + "_end"]:
            raise ConnectorError("Reversed PDBML alignment interval.")
    for key in ("pdbx_auth_seq_align_beg", "pdbx_auth_seq_align_end"):
        value[key] = _text(row, key)
        if value[key] is None:
            return None
    return value


def reference_segments(entry, accession):
    """Read every declared segment of one non-isoform UNP reference."""
    if entry is None:
        return {"status": "unknown", "value": None, "source_assertions": []}
    record = entry["record"]
    references = _indexed(record, "struct_ref", "id")
    alignments = _indexed(record, "struct_ref_seq", "align_id")
    selected = set()
    statements = []
    for key, (index, row) in references.items():
        if (
            _text(row, "db_name") == "UNP"
            and _text(row, "pdbx_db_accession") == accession
            and _text(row, "pdbx_db_isoform") is None
        ):
            selected.add(key)
            statements.append(_statement(entry, "struct_ref", index, row))

    segments = []
    aligned = set()
    incomplete = False
    for index, row in alignments.values():
        key = _text(row, "ref_id")
        if key not in references:
            raise ConnectorError("PDBML alignment lacks a unique reference row.")
        parent = references[key][1]
        target = _text(row, "pdbx_db_accession")
        if key not in selected and target != accession:
            continue
        if _text(row, "pdbx_PDB_id_code") not in (None, entry["query"]["pdb_id"]):
            raise ConnectorError("PDBML alignment names a different PDB entry.")
        if target is not None and target != _text(parent, "pdbx_db_accession"):
            raise ConnectorError("PDBML alignment and reference accessions disagree.")
        if key not in selected:
            continue
        statements.append(_statement(entry, "struct_ref_seq", index, row))
        aligned.add(key)
        segment = _segment(parent, row)
        if segment is None or parent.get("pdbx_db_isoform") == "?":
            incomplete = True
        else:
            segments.append(segment)

    if not selected:
        status = "not_stated"
    elif incomplete or aligned != selected:
        status = "incomplete"
    else:
        status = "known"
    # Native row order and local join keys can change between releases.
    segments.sort(
        key=lambda s: (
            s["entity_id"],
            s["pdbx_strand_id"],
            s["seq_align_beg"],
            canonical_json(s),
        )
    )
    return {
        "status": status,
        "value": segments if status == "known" else None,
        "source_assertions": statements,
    }
