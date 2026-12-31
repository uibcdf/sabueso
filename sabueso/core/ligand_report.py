"""A local reading of protein sites, tested forms and stated pharmacological actions."""

from collections import defaultdict
from copy import deepcopy
from re import fullmatch

from sabueso._private.argdigest.argument.ligand_deck import digest_ligand_deck
from sabueso.mappings.molecule_identity import (
    is_standard_inchikey,
    linked_records,
    unichem_records,
)

from .errors import ArgumentError
from .ligand_assay import context as assay_context
from .ligand_enrichment import acquisitions
from .ligand_sites import _structure_statements
from .source_assertion_store import generate_source_assertion_id

RULE = "protein_ligand_report@1"
MODULATOR_RULE = "protein_ligand_report@2"
ROAD_RULE = "protein_ligand_report@3"
Q_BIOLIP_RULE = "protein_ligand_report@4"
KINETICS_RULE = "protein_ligand_report@5"
_AREAS = {
    "features_positional.active_site",
    "features_positional.binding_site",
    "features_positional.family_site",
    "relationships.has_ligand_site",
    "relationships.has_structure (entry details)",
    "relationships.has_bioactivity",
    "relationships.engages",
}
ENDPOINT_GROUPS = {
    "affinity": ("Kd", "Ki"),
    "inhibition_assays": ("IC50", "Inhibition"),
}
ENDPOINT_KINDS = {
    "Kd": "dissociation_constant",
    "Ki": "inhibition_constant",
    "IC50": "half_maximal_inhibition",
    "EC50": "half_maximal_effect",
    "Inhibition": "inhibition_readout",
}


def _original(card, key, path):
    fact = card.source_assertion_store.get(key)
    if not fact or fact.get("id") != key or fact.get("field_path") != path:
        return None
    source, value = fact.get("source"), fact.get("asserted_value")
    if not isinstance(source, dict) or not isinstance(value, dict):
        return None
    if key != generate_source_assertion_id(
        source.get("name"), source.get("record_id"), path, value
    ):
        return None
    return fact


def _identity_support(molecule, rel, anchor, *, allow_bindingdb):
    """A derived participant link needs all inputs, a native link one intact statement."""
    record = rel["subject_ref"]
    if record.startswith("sabio_rk.compound:"):
        from sabueso.mappings.sabio_compounds import supports_compound_identity

        if supports_compound_identity(molecule, rel, anchor):
            return list(rel["source_assertion_ids"])
        return []
    support = []
    for key in rel["source_assertion_ids"]:
        fact = _original(molecule, key, "relationships.same_as")
        if not fact:
            continue
        value = fact["asserted_value"]
        if value.get("object_ref") != anchor:
            continue
        if record.startswith("brenda.compound:") or fact["source"]["name"] == "BRENDA":
            from sabueso.mappings.brenda import supports_compound_identity

            if not supports_compound_identity(fact, record, anchor):
                continue
        elif fact["source"]["name"] == "UniChem":
            namespace, _, code = record.partition(":")
            if namespace == "bindingdb" and allow_bindingdb:
                if record not in unichem_records(value):
                    continue
            elif code not in linked_records(value).get(namespace, ()):
                continue
        elif fact["subject_ref"] != record:
            continue
        support.append(key)
    return support


def _identity_links(deck, *, include_bindingdb=False):
    """Check that each bridge between records refers to the same exact anchor."""
    links = defaultdict(list)
    if deck is None:
        return links
    selected = set()
    for intake in acquisitions(deck):
        selection = intake.get("selection")
        if isinstance(selection, dict) and selection.get("rule") in {
            "selected_ligand_records@2",
            "selected_ligand_records@3",
            "selected_ligand_records@4",
        }:
            selected.update(selection["records"])
    for member, molecule in enumerate(deck.cards):
        anchor = (molecule.id or "").removeprefix("sabueso:small_molecule:")
        if not anchor.startswith("inchikey:") or not is_standard_inchikey(anchor[9:]):
            continue
        for rel in molecule.relationships("same_as", object_ref=anchor):
            record = rel["subject_ref"]
            support = _identity_support(
                molecule,
                rel,
                anchor,
                allow_bindingdb=include_bindingdb or record in selected,
            )
            if support:
                links[record].append(
                    {
                        "member_index": member,
                        "anchor": anchor,
                        "relationship_id": rel["id"],
                        "source_assertion_ids": support,
                    }
                )
    return links


def _identities(card, deck, records):
    """Partition the observed records. Never transfer a site to an assay parent."""
    glossary = {}
    for key, info in card.entities().items():
        if info["entity_type"] == "small_molecule":
            for ref in [key, *info["records"]]:
                glossary[ref] = (key, info)
    links = _identity_links(deck)
    groups = {}
    for ref in sorted(records):
        key, info = glossary.get(ref, (ref, {}))
        aliases = sorted({key, *info.get("records", ())})
        evidence = [dict(link, record=r) for r in aliases for link in links.get(r, ())]
        anchors = {r for r in aliases if r.startswith("inchikey:")}
        anchors.update(link["anchor"] for link in evidence)
        conflict = len(anchors) > 1
        # Competing anchors must not produce an implicit chemical equivalence.
        group = ref if conflict else next(iter(anchors), key)
        row = groups.setdefault(
            group,
            {
                "ligand_ref": group,
                "records": [],
                "names": [],
                "identity": {
                    "status": "conflicting"
                    if conflict
                    else "anchored"
                    if anchors
                    else "source_records",
                    "anchors": sorted(anchors),
                    "support": [],
                },
            },
        )
        row["records"].append(ref)
        if not conflict:
            row["names"] = sorted(set(row["names"]).union(info.get("names", ())))
        if not any(v["key"] == key for v in row["identity"]["support"]):
            row["identity"]["support"].append(
                {
                    "key": key,
                    "aliases": aliases,
                    "resolution": info.get("identity"),
                    "deck_links": evidence,
                }
            )
    return groups


def _action(facts, rel):
    """Index only explicit actions on the original, corresponding activity."""
    q = rel["qualifiers"]
    action = q["measurement"].get("action_type")
    if not isinstance(action, dict) or not isinstance(action.get("action_type"), str):
        return None
    for fact in facts:
        original = fact["asserted_value"]
        activity = original.get("activity") or {}
        if (
            fact["source"]["name"] == "ChEMBL"
            and isinstance(activity, dict)
            and q.get("activity_id") is not None
            and original.get("object_ref") == rel["object_ref"]
            and activity.get("activity_id") == q.get("activity_id")
            and activity.get("action_type") == action
        ):
            return {**action, "source_assertion_id": fact["id"]}
    return None


def _measurements(card, view, relationships):
    assays = {}
    for item in view["items"]:
        for reading in item["measurements"]:
            rel = relationships[reading["relationship_id"]]
            q = rel["qualifiers"]
            facts = []
            others = []
            for key in rel["source_assertion_ids"]:
                if fact := _original(card, key, "relationships.has_bioactivity"):
                    facts.append(fact)
                else:
                    others.append(key)
            assay = None
            if len(others) == 1:
                key = others[0]
                if key not in assays:
                    assays[key] = _original(
                        card, key, "relationships.has_bioactivity.assay"
                    )
                assay = assays[key]
            yield {
                **reading,
                "endpoint_kind": ENDPOINT_KINDS.get(reading["type"], "other"),
                "result_status": "quantified"
                if reading["value"] is not None
                else "not_determined"
                if reading["class"] == "not_determined"
                else "not_quantified",
                "reported_action": _action(facts, rel),
                "parent_ref": q.get("parent_molecule"),
                "assay_context": assay_context(rel, reading["source"], facts, assay),
                "assay_record": q.get("assay"),
                "document_record": q.get("document"),
                "reported_measurement": q["measurement"],
                "source_assertion_ids": rel["source_assertion_ids"],
            }


def _annotation_ref(site):
    # A label distinguishes sites. It is never a compound identifier.
    ligand = site.get("ligand") or {}
    code = ligand.get("id")
    if isinstance(code, str) and (
        match := fullmatch(r"(?:ChEBI:)?CHEBI:([0-9]+)", code)
    ):
        return "chebi:" + match[1]
    return None


def _structure_records(card, relationships):
    codes = {
        ligand["comp_id"]
        for rel in card.relationships("has_structure")
        for ligand in rel["qualifiers"].get("ligands") or ()
        if ligand.get("comp_id")
    }
    for code in sorted(codes):
        _, instances, identifiers = _structure_statements(card, code)
        for key in identifiers:
            rel = relationships[key]
            yield {
                "ligand_ref": f"pdb.ligand:{code}",
                "structure_ref": rel["object_ref"],
                "relationship_id": key,
                "source_assertion_ids": rel["source_assertion_ids"],
                "instances": [i for i in instances if i["relationship_id"] == key],
            }


def _site_status(item, coverage):
    if any(
        site["positions"]
        for site in item["sites"] + item["annotations"] + item["engagements"]
    ) or any(
        i["positions"] for entry in item["structures"] for i in entry["instances"]
    ):
        return "reported"
    if (
        item["sites"]
        or item["annotations"]
        or item["engagements"]
        or item.get("road_sites")
        or item.get("q_biolip_sites")
    ):
        return "reported_unmapped"
    if item["identity"]["status"] == "conflicting":
        return "conflicting_identity"
    # A missing match is scoped specifically to the structural site search.
    state = next(
        (
            row["state"]
            for row in coverage
            if row["area"] == "relationships.has_ligand_site"
            and row["source"] == "PDBe-KB"
        ),
        "not_queried",
    )
    return "not_linked" if state == "known" else state


def ligand_report(card, deck, *, _pin=None):
    """Combine retained observations on one protein, without acquiring related Cards."""
    digest_ligand_deck(deck)
    if card.meta.get("entity_type") != "protein":
        raise ArgumentError(
            "A ligand report requires a protein Card.", argument="protein_card"
        )
    from .ligand_investigation import RULE as INVESTIGATION_RULE
    from .ligand_sites import ligand_sites_view

    # Use the capture's pin only within this reading. Cards are mutable.
    pin = _pin or card.pinned_ref()
    sites = ligand_sites_view(
        card, investigation_flag_rule=INVESTIGATION_RULE, _pin=pin
    )
    bio = card.bioactivities()
    relationships = {r["id"]: r for r in card.relationships()}
    coverage = [r for r in card.knowledge_state()["rows"] if r["area"] in _AREAS]
    by_ref = defaultdict(lambda: defaultdict(list))
    for key in ("items", "curated_engagements"):
        for site in sites[key]:
            rel = relationships[site["relationship_id"]]
            field = "sites" if key == "items" else "engagements"
            by_ref[site["ligand_ref"]][field].append(
                {**site, "source_assertion_ids": rel["source_assertion_ids"]}
            )
    for annotation in sites["annotated_sites"]:
        if ref := _annotation_ref(annotation):
            by_ref[ref]["annotations"].append(annotation)
    for structure in _structure_records(card, relationships):
        by_ref[structure["ligand_ref"]]["structures"].append(structure)
    for row in _measurements(card, bio, relationships):
        by_ref[row["molecule_ref"]]["measurements"].append(row)

    requested = {r.get("source") for r in card.quality.get("enrichments", [])}
    extra = {}
    site_fields = []
    for provider, field in (("ROAD", "road_sites"), ("Q-BioLiP", "q_biolip_sites")):
        if provider not in requested:
            continue
        site_fields.append(field)
        if provider == "Q-BioLiP":
            extra["q_biolip_polymer_sites"] = []
        answer = card.get(**{field: True}, output="both")
        coverage.extend(answer.coverage)
        for i, site in enumerate(answer.value or []):
            supported = {
                **site,
                "source_assertion_ids": [
                    s.assertion_id for s in answer.sources if i in s.item_indices
                ],
            }
            comp_id = site["ligand"]["comp_id"]
            if comp_id is None:
                extra["q_biolip_polymer_sites"].append(supported)
                continue
            ref = f"pdb.ligand:{comp_id}"
            by_ref[ref][field].append({**supported, "ligand_ref": ref})
    groups = _identities(card, deck, by_ref)
    actions = defaultdict(list)
    endpoints = defaultdict(list)
    for ref, item in sorted(groups.items()):
        for field in (
            "sites",
            "annotations",
            "structures",
            "engagements",
            "measurements",
            *site_fields,
        ):
            item[field] = [
                row for record in item["records"] for row in by_ref[record][field]
            ]
        item["site_status"] = _site_status(item, coverage)
        item["names"] = sorted(
            set(item["names"]).union(
                name
                for site in item["annotations"]
                if (name := site["ligand"].get("name"))
            )
        )
        item["reported_actions"] = sorted(
            {
                row["reported_action"]["action_type"]
                for row in item["measurements"]
                if row["reported_action"]
            }
        )
        for action in item["reported_actions"]:
            actions[action].append(ref)
        for endpoint in sorted(
            {
                r["type"]
                for r in item["measurements"]
                if r["type"] and r["result_status"] == "quantified"
            }
        ):
            endpoints[endpoint].append(ref)
    # A role or a kinetic parameter does not establish chemical identity.
    for provider, field in (
        ("BRENDA", "enzyme_modulators"),
        ("SABIO-RK", "enzyme_kinetics"),
    ):
        if provider not in requested:
            continue
        answer = card.get(**{field: True}, output="both")
        coverage.extend(answer.coverage)
        extra[field] = [
            {
                **item,
                "source_assertion_ids": [
                    ref.assertion_id for ref in answer.sources if i in ref.item_indices
                ],
            }
            for i, item in enumerate(answer.value or [])
        ]
    return deepcopy(
        {
            "rule": KINETICS_RULE
            if "SABIO-RK" in requested
            else Q_BIOLIP_RULE
            if "Q-BioLiP" in requested
            else ROAD_RULE
            if "ROAD" in requested
            else MODULATOR_RULE
            if extra
            else RULE,
            **extra,
            "card_ref": pin,
            "ligand_deck_snapshot": deck.snapshot_id() if deck is not None else None,
            "identity_sources": [
                outcome
                for intake in acquisitions(deck)
                for outcome in intake.get("sources", [])
            ]
            if deck is not None
            else [],
            "canonical_reference": sites["canonical_reference"],
            "annotated_sites": sites["annotated_sites"],
            "items": [groups[ref] for ref in sorted(groups)],
            "by_action": dict(actions),
            "by_endpoint": dict(endpoints),
            "coverage": coverage,
            "excluded": bio["excluded"],
            "target_selection": bio["target_selection"],
            "measurement_identity": bio["measurement_identity"],
            "classification": bio["classification"],
        }
    )
