"""Read the experiment behind each declared ligand role, without pooling assays."""

from collections import defaultdict

from sabueso.mappings.chembl import map_bioactivities
from sabueso.mappings.pdbe_kb import map_ligand_sites

from .entities import _subject_ref
from .ligand_report import _original
from .ligand_site_scope import equal

RULE = "protein_ligand_effects@1"
COMPOUND_RULE = "protein_ligand_effects@2"
PARTICIPANT_RULE = "protein_ligand_effects@3"


def has_unsupported_action(report):
    """A lost action assertion cannot establish absence of an effect."""
    for item in report["items"]:
        for measurement in item["measurements"]:
            action = measurement["reported_measurement"].get("action_type")
            if (
                not measurement["reported_action"]
                and isinstance(action, dict)
                and action.get("action_type") in ("INHIBITOR", "ACTIVATOR")
            ):
                return True
    return False


def _verified_chembl(card, measurement, key):
    """Rebuild the exact tested form, endpoint and assay from the native assertions."""
    rel = card.relationship_store.get(measurement["relationship_id"])
    subject = _subject_ref(card)
    if (
        not rel
        or not subject
        or not subject.startswith("uniprot:")
        or rel["subject_ref"] != subject
        or rel["predicate"] != "has_bioactivity"
    ):
        return None
    fact = _original(card, key, "relationships.has_bioactivity")
    if not fact or fact["source"]["name"] != "ChEMBL":
        return None
    activity = fact["asserted_value"].get("activity")
    if (
        not isinstance(activity, dict)
        or fact["asserted_value"].get("object_ref") != rel["object_ref"]
    ):
        return None
    target = activity.get("target_chembl_id")
    assay_id = activity.get("assay_chembl_id")
    if (
        not target
        or not assay_id
        or target != fact["source"]["record_id"]
        or fact["subject_ref"] != f"chembl:{target}"
    ):
        return None
    assays = {}
    for other in rel["source_assertion_ids"]:
        if other == key:
            continue
        assay = _original(card, other, "relationships.has_bioactivity.assay")
        if (
            not assay
            or assays
            or assay["source"]["name"] != "ChEMBL"
            or assay["source"]["record_id"] != assay_id
            or assay["subject_ref"] != f"chembl:{assay_id}"
            or assay["asserted_value"].get("assay_chembl_id") != assay_id
        ):
            return None
        assays[assay_id] = assay["asserted_value"]
    mapped = map_bioactivities(
        {"activities": [activity], "assays": assays},
        subject.split(":", 1)[1],
        fact["retrieved_at"],
    )
    if len(mapped["relationships"]) != 1:
        return None
    expected = mapped["relationships"][0]
    fields = expected["qualifiers"]
    # A document lookup may add bibliographic fields to the relationship.
    # Require the same document ID and activity-level citation before including them.
    if (
        expected["id"] != rel["id"]
        or expected["object_ref"] != measurement["molecule_ref"]
        or not isinstance(measurement["document_record"], dict)
        or any(
            not equal(value, rel["qualifiers"].get(k))
            for k, value in fields.items()
            if k != "document"
        )
        or fields["document"]["id"] != measurement["document"]
        or any(
            measurement["document_record"].get(k) != fields["document"][k]
            for k in ("year", "id", "journal")
        )
    ):
        return None
    return fact, fields, assays.get(assay_id, {})


def _chembl_context(card, measurement):
    key = measurement["reported_action"]["source_assertion_id"]
    verified = _verified_chembl(card, measurement, key)
    if verified is None:
        return None
    fact, fields, assay = verified
    parameters = assay.get("assay_parameters")
    return {
        "effect_scope": "assay_action",
        "target_ref": fact["subject_ref"],
        "target_assignment": measurement["target_assignment"],
        "activity_id": fields["activity_id"],
        "parent_ref": fields["parent_molecule"],
        "name": fields["molecule_name"],
        "document": measurement["document_record"],
        "conditions": fields["assay"],
        "assay_parameter_count": len(parameters)
        if isinstance(parameters, list)
        else None,
        "measurements": [
            {
                "type": measurement["type"],
                "endpoint_kind": measurement["endpoint_kind"],
                "relation": measurement["relation"],
                "value": measurement["normalized"],
                "upper_value": measurement["normalized_upper"],
                "status": measurement["result_status"]
                if measurement["normalized"] is not None or measurement["value"] is None
                else "unsupported_unit",
                "reported_unit": fields["measurement"]["units"],
                "comment": fields["measurement"]["activity_comment"],
                "text_value": fields["measurement"]["text_value"],
                "flags": measurement["flags"],
                "uncertainty": measurement["uncertainty"],
            }
        ],
    }


def participant_context(entry, index):
    """Collect the constants and variables assigned to one reaction occurrence."""
    # A concentration variable belongs to the experimental context. Never
    # assign an unscoped kcat or a different participant's Ki to this role.
    linked = [p for p in entry["parameters"] if p["participant_index"] == index]
    conditions = dict(
        entry["conditions"],
        participant_variables=[p for p in linked if p["role"] == "Variable"],
    )
    measurements = []
    for p in linked:
        if p["role"] == "Constant":
            record = dict(p)
            record["value"] = record.pop("start")
            record["upper_value"] = record.pop("end")
            measurements.append(record)
    return {
        "effect_scope": "reaction_participant",
        "construct": entry["construct"],
        "reaction": entry["reaction"],
        "ec_number": entry["ec_number"],
        "pubmed_id": entry["pubmed_id"],
        "conditions": conditions,
        "measurements": measurements,
    }


def _supported_site(card, site):
    keys = site["source_assertion_ids"]
    if not keys:
        return False
    if site["source"] != "PDBe-KB":
        # The site reader already verifies individual deposit contacts.
        return True
    rel = card.relationship_store.get(site["relationship_id"])
    subject = _subject_ref(card)
    if not rel or not subject or rel["subject_ref"] != subject:
        return False
    for key in keys:
        fact = _original(card, key, "relationships.has_ligand_site")
        if (
            not fact
            or fact.get("subject_ref") != subject
            or fact["source"]["name"] != "PDBe-KB"
            or f"uniprot:{fact['source']['record_id']}" != subject
            or fact["asserted_value"].get("object_ref") != site["ligand"]["record"]
        ):
            return False
        original = fact["asserted_value"].get("ligand")
        if not isinstance(original, dict):
            return False
        mapped = map_ligand_sites(
            {"accession": fact["source"]["record_id"], "record": {"data": [original]}},
            fact["retrieved_at"],
        )["relationships"]
        if (
            len(mapped) != 1
            or mapped[0]["id"] != rel["id"]
            or not equal(mapped[0]["qualifiers"], rel["qualifiers"])
        ):
            return False
    return True


def _sites_by_ligand(card, sites):
    # Omit the ligand-wide assay list. The relationship to this experiment
    # is chemical identity only, even for a site in the same publication.
    grouped = defaultdict(list)
    unsupported = set()
    for site in sites:
        ref = site["ligand_ref"]
        if ref is None or site["identity"]["status"] == "conflicting":
            continue
        if not _supported_site(card, site):
            unsupported.add(ref)
            continue
        grouped[ref].append(
            {
                k: v
                for k, v in site.items()
                if k
                not in {
                    "ligand_measurements",
                    "measurement_scope",
                    "identity",
                    "ligand_records",
                }
            }
        )
    return grouped, unsupported


def _assay(card, ligand, measurement, sites, unsupported):
    context = _chembl_context(card, measurement)
    if context is None:
        return dict(
            effect_scope="assay_action",
            measurement_status="unverified",
            site_status="unverified",
        )
    ref = ligand["ligand_ref"]
    linked = sites.get(ref, [])
    status = ligand["site_status"]
    if ligand["identity"]["status"] == "conflicting":
        status = "conflicting_identity"
    elif ref in unsupported:
        status = "partial" if linked else "unverified"
    return dict(
        **context,
        measurement_status="linked",
        identity=ligand["identity"],
        site_status=status,
        site_scope="ligand_only" if linked else None,
        binding_sites=linked,
        source_assertion_ids=measurement["source_assertion_ids"],
    )


def read(card, report, sites):
    """One observation per verified declaration. Names never join records."""
    by_site, unsupported = _sites_by_ligand(card, sites)
    kinetics = {
        e["source_assertion_ids"][0]: e
        for e in report["enzyme_kinetics"]
        if e["record_status"] == "verified"
    }
    brenda = {
        e["source_assertion_ids"][0]: e
        for e in report["enzyme_modulators"]
        if e["record_status"] == "verified"
    }
    assays = {
        m["relationship_id"]: (item, m)
        for item in report["items"]
        for m in item["measurements"]
        if m["reported_action"]
    }
    rows = []
    for role, declarations in report["by_role"].items():
        for declaration in declarations:
            key = declaration["source_assertion_ids"][0]
            row = dict(
                declaration,
                role=role,
                role_assertion_id=key,
                measurements=[],
                conditions=None,
                binding_sites=[],
                site_scope=None,
                site_status="no_identity_link",
                measurement_status="not_supplied",
            )
            if declaration["source"] == "BRENDA":
                row.update(
                    effect_scope="enzyme_role",
                    shared_references=brenda[key]["shared_references"],
                )
            elif declaration["source"] == "SABIO-RK":
                row.update(
                    participant_context(kinetics[key], declaration["participant_index"])
                )
                row["measurement_status"] = (
                    "linked" if row["measurements"] else "no_linked_constant"
                )
            else:
                ligand, measurement = assays[declaration["relationship_id"]]
                row.update(_assay(card, ligand, measurement, by_site, unsupported))
            rows.append(row)
    return rows
