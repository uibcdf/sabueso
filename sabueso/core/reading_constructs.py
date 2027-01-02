"""Compare an assay sequence with supported intervals in a retained PDB entry."""

from collections import Counter
from copy import deepcopy

from sabueso._private.argdigest.argument.pdb_entry import digest_pdb_entry
from sabueso.tools.db._rcsb_entry import revision

from .errors import ArgumentError
from .ligand_contact_placement import _polymer_copies
from .ligand_report import _original

RULE = "assay_deposited_construct@1"


def _entry(reading, requested):
    requested = digest_pdb_entry(requested)
    entries = {t.pinned_ref(): t for t in reading.tiles if t.kind == "pdb_entry"}
    if requested is None and len(entries) == 1:
        return next(iter(entries.values()))
    if requested is not None and requested.pinned_ref() in entries:
        return entries[requested.pinned_ref()]
    raise ArgumentError("Select one PDB entry Tile retained with this reading.")


def _mapping(chain):
    """Use the verified spans, retaining gaps and declared substitutions."""
    positions = {}
    for span in chain["segments"]:
        start, end = span["reference"]
        first = span["construct"][0]
        for p in range(start, end + 1):
            positions[p] = first + p - start
    return positions


def _site_links(card, tile, chain, positions, sites):
    """Keep each supported contact with its original chain and ligand instance."""
    (author,) = chain["auth_asym_ids"]
    label = chain["label_asym_id"]
    entity = chain["entity_id"]
    ligands = {
        (inst["asym_id"], item["component_id"])
        for item in tile.inventory["entities"]
        if item["kind"] == "non-polymer"
        for inst in item["instances"]
    }
    for i, site in enumerate(sites):
        if (
            site["kind"] != "instance"
            or site["structures"] != [tile.subject_ref]
            or site["contact_status"] != "verified"
            or len(site["source_assertion_ids"]) != 1
        ):
            continue
        ligand = site["ligand"]
        if (ligand["asym_id"], ligand["comp_id"]) not in ligands:
            continue
        source = _original(
            card, site["source_assertion_ids"][0], "relationships.has_structure"
        )
        if not source or source["source"]["name"] != "RCSB PDB":
            continue
        native = source["asserted_value"]
        if (
            native.get("object_ref") != tile.subject_ref
            or native.get("subject_ref") != site["reference"]
            or revision(native.get("accession_info")) != tuple(tile.revision)
        ):
            continue
        if _polymer_copies(native).get(author) != [(entity, label)]:
            continue
        contacts = [
            j
            for j, contact in enumerate(site["residues"])
            if contact["chain"] == author
            and "uniprot:" + str(contact.get("uniprot")) == site["reference"]
            and contact["position"] in positions
            and positions[contact["position"]] == contact["seq_id"]
        ]
        if contacts:
            yield {
                "site_index": i,
                "contact_indices": contacts,
                "asym_id": ligand["asym_id"],
                "component": ligand["comp_id"],
                "source_assertion_id": source["id"],
            }


def _compare(row, chain, positions, reference):
    result = {
        "label_asym_id": chain["label_asym_id"],
        "construct_position": None,
        "deposited_residue": None,
        "assay_residue": None,
        "observed": None,
        "differences": None,
    }
    if chain["status"] != "verified":
        return {**result, "status": chain["status"], "reason": chain["reason"]}
    if row["status"] != "sequence_match":
        return {**result, "status": "unverified_assay", "reason": row["reason"]}
    sequence = row["variant_sequence"]["sequence"]
    position = row["reference_position"]
    substitutions = {
        s["reference_position"]: s["construct_residue"] for s in chain["substitutions"]
    }
    deposited = {p: substitutions.get(p, reference[p - 1]) for p in positions}
    result["differences"] = [
        {
            "reference_position": p,
            "construct_position": positions[p],
            "assay_residue": sequence[p - 1],
            "deposited_residue": residue,
        }
        for p, residue in deposited.items()
        if sequence[p - 1] != residue
    ]
    result["assay_residue"] = sequence[position - 1]
    if position not in positions:
        deleted = any(a <= position <= b for a, b in chain["deleted_reference_ranges"])
        return {
            **result,
            "status": "deleted" if deleted else "outside_mapping",
            "reason": "no_deposited_residue_at_position",
        }
    scheme = chain["scheme"]
    if scheme["status"] == "acquired":
        result["observed"] = any(
            a <= position <= b for a, b in scheme["observed_reference_ranges"]
        )
    residue = deposited[position]
    return {
        **result,
        "construct_position": positions[position],
        "deposited_residue": residue,
        "status": "same_residue"
        if residue == sequence[position - 1]
        else "different_residue",
        "reason": None,
    }


def constructs(reading, pdb_entry, filters):
    tile = _entry(reading, pdb_entry)
    rows = reading.assay_variants(**filters)
    reports = {}
    for scope in rows._selection["inputs"]:
        role = scope["role"]
        card = reading._cards_by_pin[scope["protein_ref"]]
        report = card.compare_constructs(tile)
        scope["construct_report"] = report
        reference = reading.get(role=role, canonical_sequence=True)
        chains = [
            (i, c, _mapping(c) if c["status"] == "verified" else {})
            for i, c in enumerate(report["chains"])
            if c["status"] != "not_target"
        ]
        reports[role] = card, reference, chains

    site_links = {}
    for row in rows:
        card, reference, chains = reports[row["role"]]
        results = []
        for index, chain, positions in chains:
            result = _compare(row, chain, positions, reference)
            result["chain_index"] = index
            key = (row["role"], row["profile_index"], index)
            if key not in site_links:
                site_links[key] = (
                    list(
                        _site_links(card, tile, chain, positions, row["binding_sites"])
                    )
                    if positions
                    else []
                )
            result["deposited_sites"] = deepcopy(site_links[key])
            results.append(result)
        states = {r["status"] for r in results}
        row.update(
            rule=RULE,
            structure_ref=tile.subject_ref,
            entry_ref=tile.pinned_ref(),
            variant_status=row["status"],
            variant_reason=row["reason"],
            status=next(iter(states))
            if len(states) == 1
            else "mixed"
            if states
            else "no_target_chain",
            reason=results[0]["reason"] if len(states) == 1 else None,
            deposited_chains=results,
            deposited_residues=tuple(
                f"{r['label_asym_id']} {r['deposited_residue']}{r['construct_position']}"
                for r in results
                if r["deposited_residue"]
            ),
            ligand_instances=tuple(
                dict.fromkeys(
                    link["asym_id"] for r in results for link in r["deposited_sites"]
                )
            ),
        )
    rows._selection.update(
        rule=RULE,
        property="assay_constructs",
        entry_ref=tile.pinned_ref(),
        construct_statuses=dict(Counter(row["status"] for row in rows)),
    )
    return rows
