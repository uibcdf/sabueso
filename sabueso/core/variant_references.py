"""Trace a reported substitution to a canonical feature through an explicit allele."""

import re
from dataclasses import replace

from sabueso.mappings._hgvs import THREE
from sabueso.mappings.clinvar_vcv import FIELD, SOURCE, parse

from .errors import ConnectorError
from .functional_effects import _supported_items
from .ligand_report import _original
from .ligand_site_scope import equal, reference
from .molecular_properties import (
    _add_support,
    _card_annotation_list,
    _citations,
    sequence_changes,
)

RULE = "clinvar_feature_correspondence@1"
CLAIM_RULE = "catalytic_variant_correspondence@1"


def _verified(card, canonical, row):
    ids = row["source_assertion_ids"]
    fact = _original(card, ids[0], FIELD) if len(ids) == 1 else None
    if not fact or fact["subject_ref"] != canonical["sequence_ref"]:
        return False
    vcv = row.get("vcv")
    if not isinstance(vcv, str):
        return False
    source = fact["source"]
    if (
        source["name"] != SOURCE
        or source["record_id"] != vcv
        or source.get("version") != vcv.split(".")[-1]
    ):
        return False
    try:
        return equal(
            parse(fact["asserted_value"].get("xml"), vcv), fact.get("normalized_value")
        )
    except ConnectorError:
        return False


def _link(card, canonical, row, features):
    """Only UniProt places the feature. The preferred name corroborates it."""
    if canonical["status"] != "comparable":
        return canonical["reason"]
    accession = canonical["sequence_ref"].split(":")[1]
    links = [s for s in row["uniprot_features"] if s.startswith(accession + "#")]
    if len(links) != 1:
        return "ambiguous_feature_reference"
    feature_id = links[0].partition("#")[2]
    if not re.fullmatch(r"VAR_[0-9]+", feature_id):
        return "invalid_feature_reference"
    matches = [
        f
        for f in features
        if f["kind"] == "natural_variant"
        and f["annotation"].get("feature_id") == feature_id
    ]
    if len(matches) != 1:
        return "feature_missing_or_ambiguous"
    feature = matches[0]
    ids = feature["source_assertion_ids"]
    fact = (
        _original(card, ids[0], "features_positional.natural_variant")
        if len(ids) == 1
        else None
    )
    if (
        not fact
        or fact["source"]["name"] != "UniProt"
        or fact["subject_ref"] != canonical["sequence_ref"]
        or fact["source"].get("record_id") != accession
        or not equal(
            fact["asserted_value"],
            fact.get("source_metadata", {}).get("uniprot_feature"),
        )
        or len(feature["positions"] or []) != 1
    ):
        return "feature_support_unverified"
    native = fact["asserted_value"]
    variant = native.get("alternativeSequence") or {}
    original = variant.get("originalSequence")
    alternatives = variant.get("alternativeSequences")
    position = feature["positions"][0]
    rs = {
        x["id"]
        for x in native.get("featureCrossReferences", [])
        if x.get("database") == "dbSNP"
    }
    if (
        native.get("featureId") != feature_id
        or not rs
        or rs != set(row["dbsnp"])
        or len(rs) != 1
        or not re.fullmatch(r"rs[1-9][0-9]*", row["dbsnp"][0])
    ):
        return "variant_identifiers_disagree"
    hgvs = re.search(
        r"\((p\.([A-Z][a-z]{2})([1-9][0-9]*)([A-Z][a-z]{2}))\)$", row["preferred_name"]
    )
    if (
        not hgvs
        or hgvs[2] not in THREE
        or hgvs[4] not in THREE
        or not 1 <= position <= canonical["length"]
        or original != THREE.get(hgvs[2])
        or alternatives != [THREE.get(hgvs[4])]
        or str(position) != hgvs[3]
        or original != card.get("sequence.primary")["value"][position - 1]
        or feature["annotation"].get("substitution")
        != {"original": original, "alternatives": alternatives}
    ):
        return "substitution_or_reference_disagrees"
    row.update(
        feature_id=feature_id,
        positions=[position],
        reference=canonical["sequence_ref"],
        canonical_change=original + str(position) + alternatives[0],
        expression_conflicts=[
            s
            for s in row["protein_expressions"]
            if s.startswith(accession + ":") and s != accession + ":" + hgvs[1]
        ],
        sequence_versions=canonical["sequence_versions"],
    )
    row["source_assertion_ids"].extend([*ids, *canonical["inputs"]])
    return None


def read(card, pin, *, cite):
    answer = _card_annotation_list(card, pin, cite=True, path=FIELD)
    if not answer.value:
        return replace(
            answer, selection_rule=RULE, sources=answer.sources if cite else []
        )
    canonical = reference(card)
    features = _supported_items(sequence_changes(card, pin, cite=True))
    rows, support = [], {}
    for row in _supported_items(answer):
        if not _verified(card, canonical, row):
            continue
        row.update(positions=None, reference=None, rule=RULE)
        reason = _link(card, canonical, row, features)
        row.update(status="unresolved" if reason else "linked", reason=reason)
        _add_support(support, row["source_assertion_ids"], len(rows))
        rows.append(row)
    status = answer.status
    if not rows:
        return replace(
            answer,
            value=None,
            sources=[],
            status="unavailable",
            selection_rule=RULE,
            reason="variant_support_unverified",
        )
    if len(rows) != len(answer.value) or any(r["reason"] for r in rows):
        status = "partial"
    return replace(
        answer,
        value=rows,
        status=status,
        selection_rule=RULE,
        sources=_citations(card.source_assertion_store, support, pin) if cite else [],
    )


def for_comparison(answer, variant, publication):
    """Require one whole construct label, a stated alias and a local citation."""
    label = variant["construct"]["description"]
    result = {
        "rule": CLAIM_RULE,
        "reported_change": label,
        "status": "unresolved",
        "source_assertion_ids": [],
    }
    if answer.status != "known":
        return {**result, "reason": answer.status}
    if not isinstance(label, str) or not re.fullmatch(r"[A-Z][1-9][0-9]*[A-Z]", label):
        return {**result, "reason": "not_a_single_substitution"}
    matches = [row for row in answer.value or [] if label in row["aliases"]]
    if len(matches) != 1:
        return {**result, "reason": "alias_missing_or_ambiguous"}
    row = matches[0]
    result["source_assertion_ids"] = row["source_assertion_ids"]
    observations = [
        item
        for item in row["cited_aliases"]
        if item["alias"] == label and publication in item["publications"]
    ]
    if not observations:
        return {**result, "reason": "alias_and_publication_not_co_reported"}
    change = row["canonical_change"]
    if (change[0], change[-1]) != (label[0], label[-1]):
        return {**result, "reason": "substitution_differs"}
    return {
        **result,
        "status": "linked",
        "basis": "clinvar_alias_and_uniprot_feature",
        "citation_scope": "observation",
        "observations": observations,
        **{
            k: row[k]
            for k in (
                "vcv",
                "feature_id",
                "dbsnp",
                "reference",
                "positions",
                "canonical_change",
                "expression_conflicts",
                "sequence_versions",
            )
        },
    }
