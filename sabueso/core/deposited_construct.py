"""Original deposited construct differences on their stated sequence axes."""

from collections import defaultdict

from .errors import ArgumentError
from .source_assertion_store import make_source_assertion

CATEGORY = "struct_ref_seq_dif"
RULE = "pdb_deposited_construct_differences@1"


def _text(row, key):
    value = row.get(key)
    return value if isinstance(value, str) and value not in ("", ".", "?") else None


def _unique_rows(rows, key):
    indexed = defaultdict(list)
    for row in rows:
        ident = _text(row, key)
        if ident is not None:
            indexed[ident].append(row)
    return {ident: rows[0] for ident, rows in indexed.items() if len(rows) == 1}


def construct_differences(tile):
    if tile.kind != "pdb_entry":
        raise ArgumentError("Construct differences require a PDB entry Tile.")
    entry = tile.source_entry()
    result = {
        "rule": RULE,
        "entry_ref": tile.pinned_ref(),
        "structure_ref": tile.subject_ref,
        "entry_revision": tile.revision,
        "status": "unavailable",
        "items": [],
        "sources": [],
    }
    inventory = entry.inventory
    _, *headers = entry.sources
    if inventory["status"] != "complete" or len(headers) != 1:
        return {**result, "reason": inventory["reason"]}
    header = headers[0]
    record = header["record"]
    categories = record["categories"]
    rows = categories.get(CATEGORY, ())
    source = {"name": "wwPDB", "sha256": record["sha256"], "category": CATEGORY}
    if not rows:
        return {**result, "status": "not_stated", "archive": source}
    references = _unique_rows(categories.get("struct_ref", ()), "id")
    alignments = _unique_rows(categories.get("struct_ref_seq", ()), "align_id")
    labels = defaultdict(list)
    for entity in inventory["entities"]:
        for instance in entity["instances"]:
            for author in instance["auth_asym_ids"]:
                labels[entity["entity_id"], author].append(instance["asym_id"])
    for index, row in enumerate(rows):
        author = _text(row, "pdbx_pdb_strand_id")
        accession = _text(row, "pdbx_seq_db_accession_code")
        alignment = alignments.get(_text(row, "align_id"), {})
        reference = references.get(_text(alignment, "ref_id"), {})
        stated_entry = _text(row, "pdbx_pdb_id_code")
        native_position = _text(row, "pdbx_seq_db_seq_num")
        entity = None
        if (
            stated_entry == entry.accession
            and _text(alignment, "pdbx_PDB_id_code") in (None, stated_entry)
            and author
            and author == _text(alignment, "pdbx_strand_id")
            and accession
            and accession == _text(reference, "pdbx_db_accession")
            and _text(alignment, "pdbx_db_accession") in (None, accession)
            and _text(row, "pdbx_seq_db_name") == _text(reference, "db_name")
        ):
            entity = _text(reference, "entity_id")
        label = labels[entity, author]
        detail = (_text(row, "details") or "").casefold()
        if detail == "engineered mutation":
            kind = (
                "engineered_substitution"
                if _text(row, "mon_id") and _text(row, "db_mon_id")
                else "engineered_mutation"
            )
        else:
            kind = "deletion" if detail == "deletion" else "other_difference"
        claim = make_source_assertion(
            "pdb_entry.construct_difference",
            row,
            "wwPDB",
            entry.accession,
            header.get("retrieved_at"),
            subject_ref=tile.subject_ref,
        )
        claim["source_metadata"] = {
            "archive": source,
            "record_path": [CATEGORY, index],
            "entry_revision": tile.revision,
            "entry_ref": result["entry_ref"],
        }
        result["sources"].append(claim)
        result["items"].append(
            {
                "kind": kind,
                "ordinal": _text(row, "pdbx_ordinal"),
                "alignment_id": _text(row, "align_id"),
                "reference_database": _text(row, "pdbx_seq_db_name"),
                "reference_accession": accession,
                "reference_position": int(native_position)
                if native_position
                and native_position.isascii()
                and native_position.isdecimal()
                else None,
                "canonical_position": None,
                "canonical_position_status": "not_projected",
                "entity_id": entity,
                "label_asym_id": label[0] if len(label) == 1 else None,
                "label_seq_id": _text(row, "seq_num"),
                "auth_asym_id": author,
                "auth_seq_id": _text(row, "pdbx_auth_seq_num"),
                "auth_insertion_code": _text(row, "pdbx_pdb_ins_code"),
                "source_assertion_id": claim["id"],
            }
        )
    return {**result, "status": "acquired", "archive": source}
