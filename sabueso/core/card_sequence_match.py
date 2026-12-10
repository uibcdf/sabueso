"""Interpret local sequence alignments as compatibility with one captured Card."""

from collections import defaultdict
from inspect import signature

from .molecular_properties import canonical_sequence
from .molecular_query_native import observed_protein_sequence
from .sequence_alignment import measurements

RULE = "card_sequence_compatibility@1"
CRITERIA = {
    "min_identity": 1.0,
    "min_query_coverage": 1.0,
    "min_reference_coverage": 0.9,
}


def _alignment(msm, query, reference):
    from molsysmt._private.smonitor import ArgumentError as ProviderArgumentError

    inputs = {
        "molecular_system": f"amino_acids_1:{query}",
        "reference_molecular_system": f"amino_acids_1:{reference}",
    }
    align = msm.topology.get_sequence_alignment
    if "alignment_index" not in signature(align).parameters:
        return align(**inputs), "uniqueness_unavailable"
    try:
        return align(**inputs, alignment_index=None), "unique"
    except ProviderArgumentError as error:
        if error.extra.get("argument") != "alignment_index":
            raise
        return align(**inputs, alignment_index=0), "ambiguous"


def _placements(aligned_query, aligned_reference, groups):
    placements = []
    query_position = reference_position = 0
    for observed, canonical in zip(aligned_query, aligned_reference, strict=True):
        if observed != "-":
            query_position += 1
        if canonical != "-":
            reference_position += 1
        if observed != "-" and canonical != "-":
            placements.append(
                {
                    "group_index": groups[query_position - 1],
                    "observed_position": query_position,
                    "reference_position": reference_position,
                    "observed_residue": observed,
                    "reference_residue": canonical,
                }
            )
    return placements


def _compare(scope, system, index, reference, groups, criteria):
    from molsysmt._private.smonitor import ArgumentError as ProviderArgumentError

    try:
        query = observed_protein_sequence(scope, system, index)
        if query is None:
            return {"status": "unresolved", "reason": "observed_sequence_unavailable"}
        (aligned_query, aligned_reference), placement = _alignment(
            scope.msm, query, reference
        )
    except (ProviderArgumentError, ValueError, KeyError, IndexError, OverflowError):
        return {"status": "unresolved", "reason": "alignment_unavailable"}

    result = measurements(query, reference, aligned_query, aligned_reference)
    pairs = result["paired"]
    identity = result["matches"] / pairs if pairs else 0.0
    compatible = (
        pairs > 0
        and identity >= criteria["min_identity"]
        and result["query_coverage"] >= criteria["min_query_coverage"]
        and result["reference_coverage"] >= criteria["min_reference_coverage"]
    )
    inconclusive = placement in {"ambiguous", "uniqueness_unavailable"}
    if placement == "unique" and len(groups) != len(query):
        placement = "group_axis_unverified"
    return {
        **result,
        "status": "compatible"
        if compatible
        else "unresolved"
        if inconclusive
        else "incompatible",
        "reason": None
        if compatible
        else placement
        if inconclusive
        else "sequence_criteria_not_met",
        "paired_identity": identity,
        "query_identity": result["matches"] / result["query_length"],
        "gaps_in_query": aligned_query.count("-"),
        "gaps_in_reference": aligned_reference.count("-"),
        "placement_status": placement,
        "placements": _placements(aligned_query, aligned_reference, groups)
        if placement == "unique"
        else [],
    }


def compare_copies(card, scope, system, criteria):
    """Get comparison records in supplied molecule order and their reference support."""
    result = {"rule": RULE, "criteria": criteria, "copies": []}
    if (
        card.meta.get("entity_type") != "protein"
        or not card.id
        or not card.id.startswith("sabueso:protein:uniprot:")
    ):
        return result, [], "unresolved", "unsupported_card_identity"
    eligible = [
        index
        for index, kind in enumerate(scope.types)
        if kind in {"protein", "peptide"}
    ]
    if not eligible:
        return result, [], "absent", "no_protein_molecules"
    pin = card.pinned_ref()
    reference = canonical_sequence(card, pin, cite=True)
    result["reference"] = {
        "card_ref": pin,
        "accession": card.id.removeprefix("sabueso:protein:uniprot:"),
        "sequence_versions": [
            source.revision
            for source in reference.sources
            if source.revision is not None
        ],
        "source_assertion_ids": [source.assertion_id for source in reference.sources],
    }
    if reference.status != "known":
        return (
            result,
            reference.sources,
            reference.status if reference.status == "conflicting" else "unresolved",
            "canonical_sequence_unverified",
        )

    msm = scope.msm
    native = msm.get(
        system,
        element="group",
        output_type="dictionary",
        molecule_index=True,
        chain_index=True,
    )
    chain_ids = msm.get(system, element="chain", chain_id=True)
    members = defaultdict(list)
    chains = defaultdict(dict)
    for group, (molecule, chain) in enumerate(
        zip(native["molecule_index"], native["chain_index"], strict=True)
    ):
        members[molecule].append(group)
        if chain is not None:
            chains[molecule][int(chain)] = chain_ids[chain]
    for index in eligible:
        result["copies"].append(
            {
                "molecule_indices": [index],
                "molecule_id": scope.topology["molecule_id"][index],
                "chain_indices": list(chains[index]),
                "chain_ids": list(chains[index].values()),
                **_compare(
                    scope, system, index, reference.value, members[index], criteria
                ),
            }
        )
    statuses = {copy["status"] for copy in result["copies"]}
    if "compatible" in statuses:
        return result, reference.sources, "compatible", None
    if "unresolved" in statuses:
        return result, reference.sources, "unresolved", "sequence_comparison_incomplete"
    return result, reference.sources, "absent", "no_sequence_compatible_copies"
