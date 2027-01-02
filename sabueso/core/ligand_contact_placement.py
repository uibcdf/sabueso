"""Locate reported RCSB contacts on their original deposited protein copy."""

from collections import defaultdict

from sabueso.tools.db._rcsb_entry import revision

RULE = "deposited_ligand_contact_placement@1"


def _source_copies(site, coord, card):
    """Resolve author chains only within the verified original neighbour inputs."""
    if not coord:
        return {}, "coordinate_unverified"
    if "deposit_assertion_id" in site:
        # A verified site_effects row also cites the publication and its curation.
        entries = [site["structure_ref"]]
        keys = [site["deposit_assertion_id"]]
        label = site["asym_id"]
        verified = site["site_status"] == "verified"
    else:
        entries = site["structures"]
        keys = site["source_assertion_ids"]
        label = site["ligand"].get("asym_id")
        verified = site["contact_status"] == "verified"
    if entries != [coord["entry"]]:
        return {}, "different_entry"
    if card is None or not verified or len(keys) != 1:
        return {}, "contact_source_unverified"
    if not label:
        return {}, "unidentified_ligand_instance"
    # The site reader already replayed these contacts from the original assertion.
    source = card.source_assertion_store.get(keys[0])["asserted_value"]
    version = revision(source.get("accession_info"))
    if version is None:
        return {}, "contact_revision_unavailable"
    if version != tuple(coord["entry_revision"]):
        return {}, "entry_revision_mismatch"
    if not coord.get("construct") or not coord.get("auth_asym_id"):
        return {}, "construct_unverified"
    return _polymer_copies(source), None


def _polymer_copies(source):
    """Index the original protein instances by author chain identifier."""
    copies = defaultdict(list)
    for entity in source["ligand_contact_inputs"]["polymer_entities"]:
        ids = entity.get("rcsb_polymer_entity_container_identifiers") or {}
        for instance in entity.get("polymer_entity_instances") or ():
            chain = (
                instance.get("rcsb_polymer_entity_instance_container_identifiers") or {}
            )
            copies[chain.get("auth_asym_id")].append(
                (ids.get("entity_id"), chain.get("asym_id"))
            )
    return copies


def contact_placements(site, binding, card):
    """Retain every source row, including contacts belonging to a different copy."""
    coord = binding["coordinate"]
    copies, problem = _source_copies(site, coord, card)
    locations = {
        p["reference_position"]: p
        for p in site["placements"]
        if "reference_position" in p
    }
    rows = []
    for index, contact in enumerate(site["residues"]):
        row = {
            "rule": RULE,
            "contact_index": index,
            "molecule_index": binding["molecule_index"],
            "status": "unmapped",
            "group_index": None,
            "chain_index": None,
        }
        rows.append(row)
        if problem:
            row["reason"] = problem
            continue
        author = contact.get("chain")
        matches = copies.get(author, ())
        location = locations.get(contact.get("position"))
        if not author or len(matches) != 1 or not all(matches[0]):
            row["reason"] = "contact_chain_unverified"
        elif author != coord["auth_asym_id"]:
            row["reason"] = "different_copy"
        elif matches[0] != (coord["entity_id"], coord["label_asym_id"]):
            row["reason"] = "contact_chain_mismatch"
        elif (
            location is None
            or coord["identifier"] != f"uniprot:{contact.get('uniprot')}"
        ):
            row["reason"] = "contact_reference_unverified"
        elif location.get("construct_position") != contact["seq_id"]:
            row["reason"] = "contact_position_mismatch"
        else:
            row.update(location, rule=RULE)
    return rows
