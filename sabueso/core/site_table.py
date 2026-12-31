"""Project complete source sites once across the selected protein copies."""

from functools import partial

from sabueso._private.argdigest import arg_digest

from .errors import ArgumentError
from .protein_table import SiteTable, project_table
from .tables import (
    _identity_assertions,
    _join,
    _placements,
    _protein_context,
    _protein_groups,
    _unique,
)

RULE = "protein_site_table@1"


def _numbers(row, kind, field):
    """Keep provider PDB numbers and deposited polymer seq_id on separate axes."""
    if row["kind"] != kind:
        return None
    return (
        _join(
            [
                f"{residue['chain'] or '?'}:{residue[field]}{residue.get('insertion_code') or ''}"
                for residue in row["residues"] or ()
            ]
        )
        or None
    )


def _observation(row):
    ligand = row["ligand"] or {}
    record = row.get("record") or {}
    scope = record.get("scope") or {}
    annotation = record.get("recorded_annotation")
    location = annotation.get("location") if isinstance(annotation, dict) else None
    axis = location.get("sequence") if isinstance(location, dict) else None
    bounds = axis if isinstance(axis, dict) else {}
    identity = row.get("identity") or {}
    citation = row.get("primary_citation") or {}
    return {
        "site": row["site"],
        "kind": row["kind"],
        "source": row["source"],
        "support_status": row["support_status"],
        "site_id": row.get("site_id"),
        "description": record.get("description"),
        "publication": record.get("publication")
        or ("pubmed:" + str(citation["pubmed"]) if citation.get("pubmed") else None),
        "doi": citation.get("doi"),
        "signature": record.get("signature"),
        "eco_codes": _join(record.get("evidence")),
        "reference": row["reference"],
        "sequence_versions": _join(row["sequence_versions"]),
        "source_start": bounds.get("start"),
        "source_end": bounds.get("end"),
        "start_modifier": bounds.get("start_modifier"),
        "end_modifier": bounds.get("end_modifier"),
        "positions": _join(row["positions"]) or None,
        "residue_labels": _join(row["residue_labels"]) or None,
        "mapping_reason": scope.get("reason")
        or ((row.get("comparison") or {}).get("contact_scope") or {}).get("reason"),
        "ligand_ref": row["site_ligand_ref"],
        "ligand_name": ligand.get("name"),
        "ligand_label": ligand.get("label"),
        "identity_ref": row["ligand_ref"],
        "identity_status": identity.get("status"),
        "structures": _join(row["structures"]),
        "pdb_residues": _numbers(row, "provider_site", "number"),
        "contact_seq_ids": _numbers(row, "instance", "seq_id"),
        "assembly_id": row.get("assembly_id"),
        "chains": _join(row["chains"]),
        "asym_id": ligand.get("asym_id"),
        "ligand_chain": ligand.get("chain"),
        "ligand_number": ligand.get("number"),
        "insertion_code": ligand.get("insertion_code"),
        "provider_locator": ligand.get("provider_locator"),
        "contact_status": row.get("contact_status"),
        "overlap_status": row.get("overlap_status"),
        "active_positions": _unique(
            p
            for s in row["overlaps"]
            if s["kind"] == "active_site"
            for p in s["matched"]
        ),
        "family_positions": _unique(
            p
            for s in row["overlaps"]
            if s["kind"] == "family_site"
            for p in s["matched"]
        ),
        "source_assertion_ids": _join(row["source_assertion_ids"]),
        "unverified_assertion_ids": _join(row.get("unverified_assertion_ids")),
        "reference_assertion_ids": _join(row["reference_assertion_ids"]),
        "identity_assertion_ids": _identity_assertions([identity]),
        "overlap_assertion_ids": _unique(
            s["source_assertion_id"] for s in row["overlaps"]
        ),
    }


def _native(copies):
    """Canonical placement, deposited contacts and ligand copy checks are independent."""
    contacts = [p for r in copies for p in r.get("contact_placements", ())]
    checks = [r["ligand_copies"] for r in copies if "ligand_copies" in r]
    matches = [m for check in checks for m in check["matches"]]
    return {
        **_placements(copies),
        "contact_placement_status": _unique(p["status"] for p in contacts),
        "contact_reasons": _unique(p.get("reason") for p in contacts),
        "contact_groups": _unique(
            f"{p['molecule_index']}:{p['group_index']}"
            for p in contacts
            if p["status"] == "placed"
        ),
        "copy_status": _unique(c["status"] for c in checks),
        "copy_reasons": _unique(c.get("reason") for c in checks),
        "ligand_indices": _unique(m["molecule_index"] for m in matches),
        "ligand_card_refs": _unique(m["card_ref"] for m in matches),
        "copy_assertion_ids": _unique(
            k
            for m in matches
            for k in (*m["source_assertion_ids"], *m["tile_source_assertion_ids"])
        ),
    }


def _copy(index, answer, item, observation, site_index):
    """Keep only the placement facts needed after the original answer is gone."""
    binding = answer.binding or {}
    if binding.get("molecule_index") is None:
        raise ArgumentError(
            argument="site_reading", reason="placement lacks a native molecule"
        )
    coordinate = binding.get("coordinate") or {}
    construct = coordinate.get("construct") or {}
    site = {
        "input_index": index,
        "molecule_index": binding["molecule_index"],
        "entity_index": binding.get("entity_index"),
        "site_index": site_index,
        "protein_ref": answer.subject_ref,
        "entry": coordinate.get("entry"),
        "label_asym_id": coordinate.get("label_asym_id"),
        "auth_asym_id": coordinate.get("auth_asym_id"),
        "parent_molecule_index": coordinate.get("parent_molecule_index"),
        "tile_ref": coordinate.get("tile_ref"),
        "file_sha256": coordinate.get("file_sha256"),
        "coordinate_rule": coordinate.get("rule"),
        "construct_assertion_ids": _join(construct.get("source_assertion_ids")),
        "card_assertion_ids": _join(construct.get("card_assertion_ids")),
        **{
            k: observation[k]
            for k in (
                "site",
                "kind",
                "source",
                "reference",
                "ligand_ref",
                "support_status",
                "source_assertion_ids",
                "reference_assertion_ids",
                "unverified_assertion_ids",
            )
        },
    }
    # A site with no supported reference positions retains an unmapped row.
    expected = item["positions"] if item["positions"] is not None else [None]
    if [p.get("reference_position") for p in item["placements"]] != expected:
        raise ArgumentError(
            argument="site_reading",
            reason="placement disagrees with the reference positions",
        )
    labels = dict(zip(expected, item["residue_labels"] or ()))
    positions = []
    for p in item["placements"]:
        if p["molecule_index"] != site["molecule_index"]:
            raise ArgumentError(
                argument="site_reading", reason="placement belongs to another molecule"
            )
        reference = p.get("reference_position")
        if p["status"] == "placed" and (
            reference is None
            or not coordinate
            or coordinate.get("identifier") != item["reference"]
            or p.get("group_index") is None
        ):
            raise ArgumentError(
                argument="site_reading",
                reason="placement disagrees with the reference or copy",
            )
        positions.append(
            {
                "reference_position": reference,
                "residue_label": labels.get(reference),
                "construct_position": p.get("construct_position"),
                "chain_index": p.get("chain_index"),
                "group_index": p.get("group_index")
                if p["status"] == "placed"
                else None,
                "status": p["status"],
                "reason": p.get("reason"),
                "rule": p.get("rule"),
            }
        )
    return site, positions


def _rows(answers, site, position, ligand_ref, *, by_input):
    by_input.extend([] for _ in answers)
    for indexed in _protein_groups(answers, indexed=True):
        group = [a for _, a in indexed]
        original = group[0]
        context = _protein_context(group)
        if any(
            (a.status, a.reason, len(a.value))
            != (original.status, original.reason, len(original.value))
            for a in group[1:]
        ):
            raise ArgumentError(
                argument="site_reading",
                reason="copies disagree on status or site count",
            )
        for index, first in enumerate(original.value):
            copies = [a.value[index] for a in group]
            observation = _observation(first)
            if any(_observation(c) != observation for c in copies[1:]):
                raise ArgumentError(
                    argument="site_reading",
                    reason="copies disagree on a site observation",
                )
            if site and first["site"] != site:
                continue
            if position is not None and position not in (first["positions"] or ()):
                continue
            if ligand_ref and first["site_ligand_ref"] != ligand_ref:
                continue
            # One deposit assertion can support several distinct ligand copies.
            # Retain its exact reference alongside the instance's asym_id.
            source_ref = None
            if (
                first["kind"] == "instance"
                and first["support_status"] == "supported"
                and first["contact_status"] == "verified"
                and observation["asym_id"]
                and len(first["source_assertion_ids"]) == 1
                and any(
                    s.capture_ref == original.subject_ref
                    and s.assertion_id == first["source_assertion_ids"][0]
                    and index in s.item_indices
                    for s in original.sources
                )
            ):
                source_ref = (
                    f"{original.subject_ref}#{first['source_assertion_ids'][0]}"
                )
            for (i, answer), item in zip(indexed, copies, strict=True):
                if item.get("placements"):
                    by_input[i].append(_copy(i, answer, item, observation, index))
            yield {
                "site_index": index,
                "source_ref": source_ref,
                "relationship_id": first.get("relationship_id"),
                **observation,
                **_native(copies),
                **context,
                "rule": RULE,
            }


@arg_digest()
def site_table(
    site_reading, *, site=None, position=None, ligand_ref=None, skip_digestion=False
) -> SiteTable:
    """Tabulate reported_sites answers obtained with output="both".

    Select binding, active or family observations. A one-based canonical
    position selects the complete site. The ligand filter matches the
    exact source record. Use site_index to read all original residues.
    Use rows.placements() for the reference positions in each native copy.
    """
    by_input = []
    rows = project_table(
        "reported_sites",
        site_reading,
        partial(_rows, by_input=by_input),
        site=site,
        position=position,
        ligand_ref=ligand_ref,
    )
    rows._copies = by_input
    return rows


def protein_table(proteins, site, position, ligand_ref, options):
    from sabueso._private.argdigest.argument.ligand_ref import digest_ligand_ref
    from sabueso._private.argdigest.argument.position import digest_position
    from sabueso._private.argdigest.argument.site import digest_site

    for key in ("output", "return_indices"):
        if key in options:
            raise ArgumentError(argument=key, reason="a site table returns flat rows")
    caller = __name__ + ".site_table"
    site = digest_site(site, caller=caller)
    position = digest_position(position, caller=caller)
    ligand_ref = digest_ligand_ref(ligand_ref, caller=caller)
    reading = proteins.reported_sites(output="both", **options)
    return site_table(reading, site=site, position=position, ligand_ref=ligand_ref)
