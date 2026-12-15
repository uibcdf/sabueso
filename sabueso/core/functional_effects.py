"""Source-scoped functional statements and measurements on one protein Card."""

from collections import defaultdict
from copy import deepcopy

from .entities import _subject_ref
from .errors import ConnectorError
from .ligand_report import _original, ligand_report

RULE = "protein_functional_effects@1"
PARTICIPANT_RULE = "sabio_rk_participant_parameters@1"


def _supported_items(answer):
    refs = defaultdict(list)
    for citation in answer.sources:
        for index in citation.item_indices:
            refs[index].append(citation.assertion_id)
    return [
        {**deepcopy(item), "source_assertion_ids": refs[index]}
        for index, item in enumerate(answer.value or [])
    ]


def _change(card, item):
    """The entire feature carries the statement, including any combination."""
    description = item["annotation"].get("description")
    support = []
    for key in item["source_assertion_ids"]:
        fact = card.source_assertion_store.get(key)
        metadata = fact.get("source_metadata") or {}
        support.append(
            {
                "source_assertion_id": key,
                "source": deepcopy(fact["source"]),
                "eco": deepcopy(metadata.get("eco", [])),
                "sequence_version": metadata.get("sequence_version"),
                "locator": (metadata.get("curation") or {}).get("locator"),
            }
        )
    # Keep the literal context beside its parts. A semicolon is a reading
    # aid only. It never assigns an effect or a citation to one clause.
    return {
        **item,
        "support": support,
        "description_parts": [
            part.strip() for part in description.split(";") if part.strip()
        ]
        if support and isinstance(description, str)
        else [],
    }


def _experiment_source(card, item, provider, path):
    """Admit only an unambiguous original record for this protein."""
    ids = item["source_assertion_ids"]
    if len(ids) != 1:
        return None
    fact = _original(card, ids[0], path)
    subject = _subject_ref(card)
    if (
        not fact
        or not subject
        or not subject.startswith("uniprot:")
        or fact.get("subject_ref") != subject
        or fact["source"]["name"] != provider
    ):
        return None
    accession = subject.split(":", 1)[1]
    native = fact["asserted_value"]
    try:
        if provider == "SABIO-RK":
            from sabueso.mappings.sabio_rk import _entry

            if fact["source"]["record_id"] == str(item["entry_id"]) and _entry(
                native, accession
            ) == fact.get("normalized_value"):
                return native
        else:
            from sabueso.mappings.brenda import matches_role

            record = f"{accession}:enzyme/{item['enzyme_id']}:{item['role_id']}"
            if fact["source"]["record_id"] == record and matches_role(
                native, accession, fact.get("normalized_value")
            ):
                return native
    except ConnectorError:
        return None
    return None


def _link_parameters(entry, native):
    """Join within one native entry using its literal three-part species key."""
    participants = entry["reaction"]["participants"]
    keys = defaultdict(list)
    for index, participant in enumerate(participants):
        parts = [participant[k] for k in ("stoichiometry", "name", "role")]
        if all(part and part.strip() and "|" not in part for part in parts):
            keys[" | ".join(parts)].append(index)

    entry["participant_rule"] = PARTICIPANT_RULE
    for parameter in entry["parameters"]:
        parameter["participant_index"] = None
        if native is None:
            parameter["participant_status"] = "unsupported_record"
            continue
        species = native["kineticlaw"]["parameter"][parameter["index"]]["species"]
        key = parameter["species_key"]
        if not key:
            status = "not_stated"
        elif species.get("species_ref_type") != "Species":
            status = "unsupported_reference"
        elif key not in keys:
            status = "unmatched"
        elif len(keys[key]) != 1:
            status = "ambiguous"
        else:
            status = "linked"
            parameter["participant_index"] = keys[key][0]
        parameter["participant_status"] = status


def _roles(card, report):
    """One row per explicit role, never one row per presumed compound."""
    roles = {"inhibitor": [], "activator": []}
    for item in report["items"]:
        for measurement in item["measurements"]:
            action = measurement["reported_action"]
            if action and action["action_type"] in ("INHIBITOR", "ACTIVATOR"):
                roles[action["action_type"].lower()].append(
                    {
                        "source": "ChEMBL",
                        "ligand_ref": item["ligand_ref"],
                        "molecule_ref": measurement["molecule_ref"],
                        "relationship_id": measurement["relationship_id"],
                        "assay": measurement["assay"],
                        "source_assertion_ids": [action["source_assertion_id"]],
                    }
                )
    for item in report["enzyme_modulators"]:
        native = _experiment_source(
            card, item, "BRENDA", "annotations.enzyme_modulators"
        )
        item["record_status"] = "verified" if native else "unsupported_record"
        if native:
            role = {"inhibits": "inhibitor", "activates": "activator"}[item["effect"]]
            roles[role].append(
                {
                    "source": "BRENDA",
                    "compound_id": item["compound_id"],
                    "name": item["compound_name"],
                    "enzyme_id": item["enzyme_id"],
                    "role_id": item["role_id"],
                    "source_assertion_ids": item["source_assertion_ids"],
                }
            )
    for entry in report["enzyme_kinetics"]:
        native = _experiment_source(
            card, entry, "SABIO-RK", "annotations.enzyme_kinetics"
        )
        _link_parameters(entry, native)
        entry["record_status"] = "verified" if native else "unsupported_record"
        if not native:
            continue
        for index, participant in enumerate(entry["reaction"]["participants"]):
            if participant["role"] not in ("Inhibitor", "Activator"):
                continue
            roles[participant["role"].lower()].append(
                {
                    "source": "SABIO-RK",
                    "compound_id": participant["compound_id"],
                    "name": participant["name"],
                    "entry_id": entry["entry_id"],
                    "participant_index": index,
                    "parameter_indices": [
                        p["index"]
                        for p in entry["parameters"]
                        if p["participant_index"] == index
                    ],
                    "source_assertion_ids": entry["source_assertion_ids"],
                }
            )
    return roles


def functional_effects(card, deck):
    """Extend the local ligand reading without pooling different experiments."""
    report = ligand_report(card, deck)
    report["ligand_report_rule"] = report["rule"]
    report["rule"] = RULE
    answers = card.get(
        sequence_changes=True,
        activity_regulation=True,
        catalytic_activity=True,
        enzyme_modulators=True,
        enzyme_kinetics=True,
        output="both",
    )
    report["status"] = {name: answer.status for name, answer in answers.items()}
    for name, answer in answers.items():
        if name not in report:
            report["coverage"].extend(answer.coverage)
            report[name] = _supported_items(answer)
    report["sequence_changes"] = [
        _change(card, item) for item in report["sequence_changes"]
    ]
    paths = {
        "features_positional.natural_variant": "sequence_changes",
        "features_positional.mutagenesis": "sequence_changes",
        **{
            f"annotations.{name}": name
            for name in answers
            if name != "sequence_changes"
        },
    }
    report["conflicts"] = []
    for conflict in card.quality.get("conflicts", []):
        name = paths.get(str(conflict.get("field")).removesuffix(".value"))
        if name:
            report["conflicts"].append(deepcopy(conflict))
            report["status"][name] = "conflicting"
    report["by_role"] = _roles(card, report)
    for key in ("enzyme_kinetics", "enzyme_modulators"):
        records = report[key]
        verified = sum(row["record_status"] == "verified" for row in records)
        if verified < len(records):
            report["status"][key] = "partial" if verified else "unavailable"
    return report
