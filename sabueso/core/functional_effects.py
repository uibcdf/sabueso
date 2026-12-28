"""Source-scoped functional statements and measurements on one protein Card."""

import re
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


# A topic index locates wording inside the original annotation. Never use
# these terms to decide polarity, causation, severity or kinetic equivalence.
_TOPIC_TERMS = {
    "binding": r"binding|affinity",
    "stability": r"stability|unstable|destabili[sz]ation|thermolabile|thermostability",
    "oligomerization": r"(?:homo|hetero)?(?:dimer|trimer|tetramer|oligomer)(?:s|ic|i[sz]ation)?",
    "expression": r"expression|expressed",
    "activity": r"activity|activities|catalysis|catalytic",
}
_TOPIC_PATTERNS = {
    topic: re.compile(r"\b(?:" + terms + r")\b", re.IGNORECASE)
    for topic, terms in _TOPIC_TERMS.items()
}


def _topics(parts):
    """Index explicit words only, including negations and joint statements."""
    index = defaultdict(list)
    unmatched = []
    for i, text in enumerate(parts):
        found = [
            name for name, pattern in _TOPIC_PATTERNS.items() if pattern.search(text)
        ]
        if not found:
            unmatched.append(i)
        for topic in found:
            index[topic].append(i)
    return {
        "rule": "mutation_description_topics@1",
        "basis": "literal_terms_in_description_parts",
        "part_indices": dict(index),
        "unindexed": unmatched,
    }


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
    parts = (
        [part.strip() for part in description.split(";") if part.strip()]
        if support and isinstance(description, str)
        else []
    )
    return {
        **item,
        "support": support,
        "description_parts": parts,
        "description_topics": _topics(parts),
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
            reading = {k: v for k, v in item.items() if k != "source_assertion_ids"}
            if (
                fact["source"]["record_id"] == record
                and reading == fact.get("normalized_value")
                and matches_role(native, accession, reading)
            ):
                return native
    except ConnectorError:
        return None
    return None


def verified_brenda_compounds(card):
    """Select only exact compound links in this protein's original BRENDA roles."""
    answer = card.get(enzyme_modulators=True, output="both")
    return {
        f"brenda.compound:{item['compound_id']}"
        for item in _supported_items(answer)
        if item.get("compound_id")
        and _experiment_source(card, item, "BRENDA", "annotations.enzyme_modulators")
    }


def verified_sabio_compounds(card):
    """Accept only chemical participants of verified entries on this protein."""
    from sabueso.mappings.sabio_compounds import participant_ref

    return {
        ref
        for item in card.get(kinetic_participants=True) or ()
        if item["record_status"] == "verified"
        for participant in item["reaction"]["participants"]
        if (ref := participant_ref(participant))
    }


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


def _link_experiment(card, entry):
    native = _experiment_source(card, entry, "SABIO-RK", "annotations.enzyme_kinetics")
    _link_parameters(entry, native)
    entry["record_status"] = "verified" if native else "unsupported_record"


def _verified_status(records, status):
    verified = sum(row["record_status"] == "verified" for row in records)
    if verified < len(records):
        return "partial" if verified else "unavailable"
    return status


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
        _link_experiment(card, entry)
        if entry["record_status"] != "verified":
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


def _role_reading(card, base, *, full=False):
    """Skip sequence features for role-only queries and keep census order otherwise."""
    report = dict(base, coverage=list(base["coverage"]), status={})
    fields = dict(enzyme_modulators=True, enzyme_kinetics=True)
    if full:
        fields.update(
            sequence_changes=True, activity_regulation=True, catalytic_activity=True
        )
    for name, answer in card.get(**fields, output="both").items():
        if name in base:
            report[name] = deepcopy(base[name])
        else:
            report["coverage"].extend(answer.coverage)
            report[name] = _supported_items(answer)
        report["status"][name] = answer.status
    report["by_role"] = _roles(card, report)
    for key in ("enzyme_kinetics", "enzyme_modulators"):
        report["status"][key] = _verified_status(report[key], report["status"][key])
    return report


def functional_effects(card, deck, *, base=None):
    """Extend the local ligand reading without pooling different experiments."""
    if base is None:
        base = ligand_report(card, deck)
    report = _role_reading(card, base, full=True)
    report["ligand_report_rule"] = report["rule"]
    report["rule"] = RULE
    report["sequence_changes"] = [
        _change(card, item) for item in report["sequence_changes"]
    ]
    paths = {
        "features_positional.natural_variant": "sequence_changes",
        "features_positional.mutagenesis": "sequence_changes",
        **{
            f"annotations.{name}": name
            for name in report["status"]
            if name != "sequence_changes"
        },
    }
    report["conflicts"] = []
    for conflict in card.quality.get("conflicts", []):
        name = paths.get(str(conflict.get("field")).removesuffix(".value"))
        if name:
            report["conflicts"].append(deepcopy(conflict))
            report["status"][name] = "conflicting"
    return report
