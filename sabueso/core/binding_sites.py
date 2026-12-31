"""One observation per declared site or contact instance, on its original axes."""

from copy import deepcopy

from .ligand_report import _annotation_ref, _original
from .quantities import to_quantity

RULE = "protein_binding_sites@1"
REPORTED_RULE = "protein_reported_sites@1"


def _record(
    source,
    kind,
    ids,
    *,
    positions=None,
    structures=(),
    residues=None,
    chains=None,
    ligand=None,
    **details,
):
    return {
        "source": source,
        "kind": kind,
        "source_assertion_ids": list(ids),
        "positions": positions,
        "structures": list(structures),
        "residues": residues,
        "chains": chains,
        "ligand": ligand,
        **details,
    }


def _deposited_contacts(card, rel):
    """Reproduce the published contact rule once per retained deposit."""
    from sabueso.mappings.rcsb_ligand_contacts_v1 import map_contacts

    for key in rel["source_assertion_ids"]:
        assertion = _original(card, key, "relationships.has_structure")
        if not assertion or assertion["source"]["name"] != "RCSB PDB":
            continue
        raw = assertion["asserted_value"]
        if (
            assertion.get("subject_ref") != rel["object_ref"]
            or raw.get("object_ref") != rel["object_ref"]
            or raw.get("subject_ref") != rel["subject_ref"]
        ):
            continue
        inputs = raw.get("ligand_contact_inputs") or {}
        if isinstance(inputs.get("polymer_entities"), list):
            _, by_code, diagnostics = map_contacts(inputs["polymer_entities"])
            yield key, by_code, diagnostics["neighbor_scope"]


def _instances(card, canonical, record, deposits):
    """One exact deposit and ligand occurrence, never a union over chains."""
    from .snapshot import canonical_json

    rel = card.relationship_store.get(record["relationship_id"])
    subject = rel["subject_ref"]
    structure = record["structure_ref"]
    if rel["id"] not in deposits:
        deposits[rel["id"]] = list(_deposited_contacts(card, rel))
    for ligand in rel["qualifiers"].get("ligands") or ():
        code = ligand.get("comp_id")
        if "pdb.ligand:" + str(code) != record["ligand_ref"]:
            continue
        instances = ligand.get("instances") or []
        ids = [
            key
            for key, by_code, _ in deposits[rel["id"]]
            if canonical_json(by_code.get(code)) == canonical_json(instances)
        ]
        for instance in instances:
            contacts = deepcopy(instance.get("contacts") or [])
            if not contacts:
                continue
            positions = set()
            for contact in contacts:
                if contact.get("min_distance") is not None:
                    contact["min_distance"] = to_quantity(contact["min_distance"])
                position = contact.get("position")
                if (
                    ids
                    and canonical["status"] == "comparable"
                    and subject
                    == canonical["sequence_ref"]
                    == f"uniprot:{contact.get('uniprot')}"
                    and type(position) is int
                    and 0 < position <= canonical["length"]
                ):
                    positions.add(position)
            yield _record(
                "RCSB PDB",
                "instance",
                ids,
                structures=[structure],
                residues=contacts,
                positions=sorted(positions) or None,
                chains=instance.get("chains"),
                contact_status="verified" if ids else "unverified",
                contact_rule="rcsb_ligand_contacts@1",
                ligand={
                    "comp_id": ligand["comp_id"],
                    "asym_id": instance.get("asym_id"),
                    "name": ligand.get("description"),
                },
                relationship_id=rel["id"],
            )


def _external(source, site):
    # Keep author numbering, insertion codes and generated chains in the
    # native record. No numerical overlap with the canonical axis follows.
    residues = site["binding_residues" if source == "ROAD" else "pdb_residues"]
    return _record(
        source,
        "provider_site",
        site["source_assertion_ids"],
        structures=["pdb:" + site["pdb_id"]],
        residues=residues,
        chains=sorted({r["chain"] for r in residues or []}) or None,
        ligand=site["ligand"],
        assembly_id=site.get("assembly_id"),
        site_id=site["site_id"],
        record=site,
    )


def _curated_positions(card, canonical, site):
    if canonical["status"] != "comparable":
        return None
    for key in site["source_assertion_ids"]:
        claim = card.source_assertion_store.get(key) or {}
        if (
            claim.get("field_path") == "relationships.engages"
            and claim.get("subject_ref") == canonical["sequence_ref"]
            and claim.get("source", {}).get("name") == "Literature"
            and claim.get("asserted_value", {}).get("residues") == site["positions"]
            and all(
                type(p) is int and 0 < p <= canonical["length"]
                for p in site["positions"]
            )
        ):
            return site["positions"]
    return None


def _observations(card, report, deposits):
    by_record = {ref: item for item in report["items"] for ref in item["records"]}
    for site in report["annotated_sites"]:
        if site["kind"] != "binding_site":
            continue
        key = site["source_assertion_id"]
        yield (
            by_record.get(_annotation_ref(site)),
            _record(
                site["source"],
                "annotation",
                [key] if key else [],
                positions=site["positions"],
                ligand=site["ligand"],
                record=site,
            ),
        )
    for item in report["items"]:
        for site in item["sites"]:
            yield (
                item,
                _record(
                    "PDBe-KB",
                    "aggregate",
                    site["source_assertion_ids"],
                    structures=site["structures"],
                    positions=site["positions"],
                    residues=site["residues"],
                    recorded_residues=site["recorded_residues"],
                    ligand={"record": site["ligand_ref"], "name": site["name"]},
                    relationship_id=site["relationship_id"],
                    comparison=site["comparison"],
                    is_solvent=site["is_solvent"],
                    significance=site["significance"],
                ),
            )
        for record in item["structures"]:
            for row in _instances(
                card, report["canonical_reference"], record, deposits
            ):
                yield item, row
        for site in item["engagements"]:
            yield (
                item,
                _record(
                    "Literature",
                    "engagement",
                    site["source_assertion_ids"],
                    residues=site["residues"],
                    positions=_curated_positions(
                        card, report["canonical_reference"], site
                    ),
                    ligand={"record": site["ligand_ref"]},
                    record=site,
                ),
            )
        for field, source in (("road_sites", "ROAD"), ("q_biolip_sites", "Q-BioLiP")):
            for site in item.get(field, []):
                yield item, _external(source, site)
    for site in report.get("q_biolip_polymer_sites", []):
        yield None, _external("Q-BioLiP", site)


def binding_sites(card, report, *, deposits=None):
    """Keep ligand-level measurements separate from site-specific support."""
    canonical = report["canonical_reference"]
    annotations = [
        site
        for site in report["annotated_sites"]
        if site["kind"] in ("active_site", "family_site")
    ]
    rows = []
    for item, row in _observations(card, report, {} if deposits is None else deposits):
        row["reference"] = canonical["sequence_ref"] if row["positions"] else None
        row["sequence_versions"] = (
            list(canonical["sequence_versions"]) if row["reference"] else []
        )
        row["reference_assertion_ids"] = (
            list(canonical["inputs"]) if row["reference"] else []
        )
        row["ligand_ref"] = item["ligand_ref"] if item else None
        row["identity"] = item["identity"] if item else None
        row["ligand_records"] = item["records"] if item else []
        row["ligand_measurements"] = item["measurements"] if item else []
        row["measurement_scope"] = "ligand_only" if row["ligand_measurements"] else None
        row["overlaps"] = []
        for site in annotations:
            if site["scope"]["status"] != "comparable":
                continue
            matched = sorted(set(row["positions"] or ()) & set(site["positions"]))
            if matched:
                row["overlaps"].append(
                    {
                        "kind": site["kind"],
                        "matched": matched,
                        "source": site["source"],
                        "description": site["description"],
                        "source_assertion_id": site["source_assertion_id"],
                    }
                )
        row["overlap_status"] = (
            "not_computed"
            if not row["positions"]
            or not any(a["scope"]["status"] == "comparable" for a in annotations)
            else "partial"
            if any(a["scope"]["status"] != "comparable" for a in annotations)
            else "computed"
        )
        rows.append(row)
    return rows


def _annotation_supported(card, annotation):
    key = annotation["source_assertion_id"]
    return bool(key and _original(card, key, annotation["scope"]["field_path"]))


def instance_source(card, site):
    """Bind an occurrence and its publication to the same deposited assertion."""
    from .entities import _subject_ref
    from .ligand_site_scope import equal

    keys = site["source_assertion_ids"]
    if (
        not site["ligand"]["asym_id"]
        or len(keys) != 1
        or site["contact_status"] != "verified"
    ):
        return None
    fact = card.source_assertion_store.get(keys[0])
    raw = fact["asserted_value"]
    rel = card.relationship_store.get(site["relationship_id"])
    if (
        raw.get("subject_ref") != _subject_ref(card)
        or site["structures"] != ["pdb:" + fact["source"]["record_id"].upper()]
        or not equal(
            raw.get("primary_citation"), rel["qualifiers"].get("primary_citation")
        )
    ):
        return None
    return fact


def reported_sites(card, report, bindings):
    """Read each source definition on its own, including unplaced observations."""
    from .ligand_observations import _site_record, _verified_site

    canonical = report["canonical_reference"]
    sequence = (
        card.get("sequence.primary")["value"]
        if canonical["status"] == "comparable"
        else None
    )
    rows = []
    supported_annotations = {
        a["source_assertion_id"]
        for a in report["annotated_sites"]
        if _annotation_supported(card, a)
    }
    for site in bindings:
        # The chemical group can also contain assay records. Filter by the
        # actual site ligand, even when a Deck provides a cross-source link.
        ligand = _site_record(site)
        row = dict(site, site="binding", site_ligand_ref=ligand)
        row["overlaps"] = [
            s
            for s in site["overlaps"]
            if s["source_assertion_id"] in supported_annotations
        ]
        if len(row["overlaps"]) != len(site["overlaps"]):
            row["overlap_status"] = "partial"
        rows.append(row)

    for annotation in report["annotated_sites"]:
        if annotation["kind"] not in {"active_site", "family_site"}:
            continue
        key = annotation["source_assertion_id"]
        positions = annotation["positions"]
        rows.append(
            _record(
                annotation["source"],
                "annotation",
                [key] if key else [],
                site=annotation["kind"].removesuffix("_site"),
                positions=positions,
                reference=canonical["sequence_ref"] if positions else None,
                sequence_versions=list(canonical["sequence_versions"])
                if positions
                else [],
                reference_assertion_ids=list(canonical["inputs"]) if positions else [],
                record=annotation,
                site_ligand_ref=None,
                ligand_ref=None,
                overlaps=[],
            )
        )

    for row in rows:
        if row["kind"] == "annotation":
            supported = row["record"]["source_assertion_id"] in supported_annotations
        else:
            supported = _verified_site(card, row)
        row["support_status"] = "supported" if supported else "unverified"
        if supported and row["kind"] == "instance":
            fact = instance_source(card, row)
            if fact and (citation := fact["asserted_value"].get("primary_citation")):
                row["primary_citation"] = deepcopy(citation)
        if not supported:
            # A failed check remains inspectable without crediting that
            # assertion as support for a molecular or positional match.
            row.update(
                unverified_assertion_ids=row["source_assertion_ids"],
                source_assertion_ids=[],
                positions=None,
                reference=None,
                sequence_versions=[],
                reference_assertion_ids=[],
                overlaps=[],
                overlap_status="not_computed",
                site_ligand_ref=None,
                ligand_ref=None,
                identity=None,
                ligand_records=[],
                ligand_measurements=[],
                measurement_scope=None,
            )
        # Positions are already checked on the exact primary sequence. No
        # author numbers or unverified annotation bounds enter these labels.
        row["residue_labels"] = (
            [f"{sequence[p - 1]}{p}" for p in row["positions"]]
            if row["positions"] and sequence
            else None
        )
    return rows
