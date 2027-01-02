"""Use checked deposited constructs for copy-specific positional getters."""

from collections import Counter, defaultdict

from .construct_comparison import RULE, _chain_mappings, _Declarations
from .construct_coordinates import deposited_groups, project_groups
from .construct_reference import reference
from .errors import ArgumentError

# Compare declarations on their native axes before using a header to interpret
# the model. A matching entry and revision alone cannot resolve a changed gap.
_COLUMNS = {
    "struct_ref": "id entity_id db_name pdbx_db_accession pdbx_db_sequence_version pdbx_align_begin pdbx_seq_one_letter_code pdbx_db_isoform",
    "struct_ref_seq": "align_id ref_id pdbx_PDB_id_code pdbx_strand_id pdbx_db_accession seq_align_beg seq_align_end db_align_beg db_align_end",
    "struct_ref_seq_dif": "align_id seq_num mon_id pdbx_seq_db_seq_num db_mon_id details",
    "pdbx_struct_mod_residue": "label_asym_id label_seq_id label_comp_id auth_asym_id auth_seq_id auth_comp_id parent_comp_id",
}


def _same_declarations(container, header):
    from .molecular_query_native import _rows

    def text(value):
        if isinstance(value, dict):
            value = value.get("value")
        return "" if value in (None, ".", "?") else "".join(str(value).split())

    for category, names in _COLUMNS.items():
        keys = names.split()

        def records(rows):
            return Counter(tuple(text(row.get(k)) for k in keys) for row in rows)

        if records(header.get(category, ())) != records(_rows(container, category)):
            return False
    return True


def projections(tile, container, atoms, by_id, selected, card_for):
    """Return only checked axes for selected, singly owned native copies."""
    from sabueso.tools.tile import verify_pdb_tile

    entry = tile.source_entry()
    if entry.inventory["status"] != "complete":
        return {}
    targets = defaultdict(set)
    for entity in entry.inventory["entities"]:
        ids = entity.get("uniprot_ids", ())
        if entity["kind"] == "polymer" and len(ids) == 1:
            targets[ids[0]].update(
                row["asym_id"]
                for row in entity["instances"]
                if row["asym_id"] in selected
            )
    if not any(targets.values()):
        return {}
    header = entry.sources[1]["record"]["categories"]
    reason = None
    if not verify_pdb_tile(tile, entry):
        reason = "entry_reconstruction_mismatch"
    elif not _same_declarations(container, header):
        reason = "coordinate_declaration_mismatch"
    if reason:
        return {
            label: {
                "status": "conflicting",
                "reason": reason,
            }
            for label in selected
        }

    report = {
        "entry_revision": tile.revision,
        "source_assertions": [],
        "construct_differences": tile.construct_differences(),
        "coordinates": {"status": "unresolved"},
    }
    data = _Declarations(entry, report)
    groups = deposited_groups(atoms, by_id, tile)
    result = {}
    for accession, labels in targets.items():
        if not labels:
            continue
        card = card_for(accession)
        if card is None:
            continue
        try:
            target, sequence, link = reference(card, tile, None)
        except ArgumentError:
            # An ordinary accession binding can exist without the reciprocal
            # link required for a deposited construct comparison.
            continue
        if target["accession"] != accession:
            continue
        report["chains"] = []
        mappings = _chain_mappings(entry, report, data, target, sequence, labels=labels)
        project_groups(report, tile, groups, mappings)
        for chain in report["chains"]:
            label = chain["label_asym_id"]
            coordinates = chain["coordinates"]
            if chain["status"] != "verified":
                result[label] = {"status": chain["status"], "reason": chain["reason"]}
                continue
            if coordinates["status"] != "verified":
                result[label] = coordinates
                continue
            rows = coordinates["groups"]
            if {row["molecule_index"] for row in rows} != {selected[label]} or len(
                {row["chain_index"] for row in rows}
            ) != 1:
                result[label] = {
                    "status": "ambiguous",
                    "reason": "ambiguous_native_copy",
                }
                continue
            result[label] = {
                "status": "verified",
                "identifier": target["subject_ref"],
                "entity_id": chain["entity_id"],
                "auth_asym_id": chain["auth_asym_ids"][0],
                "reference_sequence": sequence,
                "groups": {
                    row["reference_position"]: (row["group_index"], row["chain_index"])
                    for row in rows
                    if row["reference_position"] is not None
                },
                "construct": {
                    "rule": chain.get("segment_rule", RULE),
                    "card_ref": card.pinned_ref(),
                    "reference_sha256": target["sequence_sha256"],
                    "sequence_version": target["sequence_version"],
                    "reference_interval": chain["reference_interval"],
                    "expression_tag_ranges": chain["expression_tag_ranges"],
                    "terminal_insertion_ranges": chain["terminal_insertion_ranges"],
                    "graph_alignment_status": chain["graph_alignment_status"],
                    "segments": chain["segments"],
                    "deleted_reference_ranges": chain["deleted_reference_ranges"],
                    "unobserved_reference_ranges": coordinates[
                        "unobserved_reference_ranges"
                    ],
                    "unmapped_reference_ranges": chain["unmapped_reference_ranges"],
                    "source_assertion_ids": chain["source_assertion_ids"],
                    "card_assertion_ids": [
                        fact["id"]
                        for fact in target["source_assertions"]
                        + link["source_assertions"]
                    ],
                },
            }
    return result


def explain(row, construct):
    """Preserve placement statuses while distinguishing supported absences."""
    position = row["reference_position"]
    row["rule"] = construct["rule"]
    for segment in construct["segments"]:
        start, end = segment["reference"]
        if start <= position <= end:
            row["construct_position"] = segment["construct"][0] + position - start
            break
    if row["status"] == "unrepresented":
        for name, reason in (
            ("deleted_reference_ranges", "deleted_from_construct"),
            ("unobserved_reference_ranges", "unobserved_in_copy"),
            ("unmapped_reference_ranges", "outside_declared_mapping"),
        ):
            if any(start <= position <= end for start, end in construct[name]):
                row["reason"] = reason
                break
