"""Check structured assay substitutions against a retained protein sequence."""

from collections import Counter, defaultdict
from copy import deepcopy
from re import fullmatch

from .ligand_assay import chembl_assay_matches
from .ligand_report import _original
from .ligand_site_scope import annotation, matching
from .protein_positions import _reference

RULE = "assay_variant_sequence@1"
CHAIN = "features_positional.chain"
RESIDUES = "ACDEFGHIKLMNPQRSTVWY"


def _chains(card, axis):
    """Keep each independently supported chain span and its original statement."""
    node = card.get(CHAIN) or {}
    for index, feature in enumerate(node.get("value") or ()):
        sources, problems = matching(card, node, CHAIN, feature, axis["sequence_ref"])
        scope = annotation(
            card, axis, "chain", CHAIN, index, feature, sources, problems
        )
        if scope["status"] != "comparable":
            continue
        if any(
            source["source"]["name"] != "UniProt"
            or source["asserted_value"] != source["source_metadata"]["uniprot_feature"]
            or not _original(card, source["id"], CHAIN)
            for source in sources
        ):
            continue
        yield {
            "index": index,
            "start": scope["positions"][0],
            "end": scope["positions"][-1],
            "annotation": feature,
            "statements": deepcopy(sources),
        }


def _changes(card, answer, axis):
    """Index only exact, supported single-position annotations on this axis."""
    result = defaultdict(list)
    if answer is None:
        return result
    sources = defaultdict(list)
    for citation in answer.sources:
        for i in citation.item_indices:
            sources[i].append(citation)
    for i, item in enumerate(answer.value or ()):
        if (
            item["reference"] != axis["sequence_ref"]
            or len(item["positions"] or ()) != 1
            or not sources[i]
        ):
            continue
        sub = item["annotation"].get("substitution") or {}
        position = item["positions"][0]
        for alt in sub.get("alternatives") or ():
            if not isinstance(alt, str) or not isinstance(sub.get("original"), str):
                continue
            key = (sub["original"], position, alt)
            if not all(
                _supports_change(card, citation, item, key) for citation in sources[i]
            ):
                continue
            result[key].append({"item_index": i, "value": item, "sources": sources[i]})
    return result


def _supports_change(card, citation, item, key):
    """An annotation must state the same substitution, not just the same position."""
    fact = _original(card, citation.assertion_id, "features_positional." + item["kind"])
    if (
        not fact
        or citation.name != "UniProt"
        or fact["subject_ref"] != item["reference"]
    ):
        return False
    native = fact["asserted_value"]
    substitution = native.get("alternativeSequence") or {}
    location = native.get("location") or {}
    original, position, replacement = key
    return (
        fact.get("normalized_value") == item["annotation"]
        and substitution.get("originalSequence") == original
        and replacement in (substitution.get("alternativeSequences") or ())
        and all(
            location.get(end, {}).get("value") == position for end in ("start", "end")
        )
    )


def _inputs(reading, role):
    sequence = reading.get(role=role, canonical_sequence=True, output="both")
    card = reading._cards_by_pin[sequence.subject_ref]
    axis = _reference(card, sequence)
    changes = None
    if "sequence_changes" in reading.list_properties():
        changes = reading.get(role=role, sequence_changes=True, output="both")
    return {
        "card": card,
        "axis": axis,
        "sequence": sequence,
        "chains": list(_chains(card, axis)) if axis["status"] == "comparable" else [],
        "changes": _changes(card, changes, axis),
        "change_status": changes.status if changes is not None else "not_captured",
    }


def _check(row, data):
    """Compare the entire sequence. Text and a matching label alone are insufficient."""
    card, axis, sequence = data["card"], data["axis"], data["sequence"]
    if row["source"] != "ChEMBL":
        return "not_supplied", "provider_without_variant_sequence"
    support = {source.assertion_id for source in row["sources"]}
    if not {row["activity_assertion_id"], row["assay_assertion_id"]} <= support:
        return "unverified", "assay_or_activity_support_missing"
    activity = _original(
        card, row["activity_assertion_id"], "relationships.has_bioactivity"
    )
    assay = _original(
        card, row["assay_assertion_id"], "relationships.has_bioactivity.assay"
    )
    if not activity or activity["source"]["name"] != "ChEMBL":
        return "unverified", "activity_support_missing"
    record = activity["asserted_value"]["activity"]
    label = row["assay_variant"]
    if (
        record.get("activity_id") != row["activity_id"]
        or record.get("target_chembl_id") != activity["source"]["record_id"]
        or record.get("assay_chembl_id") != row["assay"]
        or record.get("assay_variant_mutation") != label
        or record.get("assay_description") != row["assay_description"]
        or activity["asserted_value"]["object_ref"] != row["molecule_ref"]
    ):
        return "conflicting", "activity_disagrees"
    if not chembl_assay_matches(assay, row["assay"]):
        return "unverified", "assay_support_missing"
    if "variant_sequence" not in assay["asserted_value"]:
        return "not_retained", "variant_field_not_retained"
    variant = assay["asserted_value"].get("variant_sequence")
    row["variant_sequence"] = deepcopy(variant)
    if not label and variant is None:
        return "not_stated", "no_structured_variant"
    if variant is None:
        return "unverified", "variant_sequence_missing"
    if not isinstance(variant, dict) or not isinstance(label, str):
        return "unsupported", "invalid_variant_record"
    if variant.get("mutation") != label:
        return "conflicting", "mutation_labels_disagree"
    match = fullmatch(r"([A-Z])([1-9][0-9]{0,8})([A-Z])", label)
    if (
        not match
        or match[1] not in RESIDUES
        or match[3] not in RESIDUES
        or match[1] == match[3]
    ):
        return "unsupported", "single_substitution_required"
    if axis["status"] != "comparable":
        return "unverified", axis["reason"]
    if variant.get("accession") != axis["sequence_ref"].split(":")[1]:
        return "unverified", "different_accession"
    original, position, replacement = match[1], int(match[2]), match[3]
    observed = variant.get("sequence")
    if not isinstance(observed, str) or len(observed) != axis["length"]:
        return "unverified", "full_sequence_required"
    if position > axis["length"] or sequence.value[position - 1] != original:
        return "conflicting", "reference_residue_disagrees"
    if (
        observed
        != sequence.value[: position - 1] + replacement + sequence.value[position:]
    ):
        return "conflicting", "variant_sequence_disagrees"

    changes = data["changes"].get((original, position, replacement), [])
    chains = [
        {
            **span,
            "position": position - span["start"] + 1,
            "label": f"{original}{position - span['start'] + 1}{replacement}",
        }
        for span in data["chains"]
        if span["start"] <= position <= span["end"]
    ]
    row.update(
        reference_position=position,
        changes=changes,
        feature_ids=tuple(c["value"]["annotation"].get("feature_id") for c in changes),
        chains=chains,
        chain_labels=tuple(c["label"] for c in chains),
    )
    return "sequence_match", None


def variants(reading, rows):
    """Add a detached check to each measurement without changing the capture."""
    inputs = {
        scope["role"]: _inputs(reading, scope["role"])
        for scope in rows._selection["inputs"]
    }
    for row in rows:
        data = inputs[row["role"]]
        row.update(
            rule=RULE,
            reference=data["axis"]["sequence_ref"],
            reference_sources=data["sequence"].sources,
            reference_assertion_ids=data["axis"]["source_assertion_ids"],
            sequence_versions=data["axis"]["sequence_versions"],
            change_status=data["change_status"],
            variant_sequence=None,
            reference_position=None,
            changes=[],
            feature_ids=(),
            chains=[],
            chain_labels=(),
        )
        row["status"], row["reason"] = _check(row, data)
    rows._selection.update(
        property="assay_variants",
        rule=RULE,
        variant_statuses=dict(Counter(r["status"] for r in rows)),
    )
    for scope in rows._selection["inputs"]:
        data = inputs[scope["role"]]
        scope["reference_status"] = data["axis"]["status"]
        scope["change_status"] = data["change_status"]
        scope["chain_count"] = len(data["chains"])
    return rows
