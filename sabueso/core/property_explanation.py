"""Explain a single getter slot using only its captured status and request scope."""

from copy import deepcopy

RULE = "property_explanation@1"

_MESSAGES = {
    "known": "The value is supported in the checked scope.",
    "not_stated": "The checked scope yielded no matching value.",
    "not_queried": "The required information was not queried.",
    "partial": "The answer has incomplete support or coverage.",
    "unavailable": "The requested data or their support were unavailable.",
    "unknown_coverage": "The capture does not establish what was checked.",
    "conflicting": "The retained statements disagree.",
    "ambiguous": "The subject could not be assigned uniquely.",
    "unassigned": "The subject could not be verified.",
    "not_applicable": "This property does not apply to the subject.",
}

_REASONS = {
    "unresolved_ligand_profiles": (
        "Some observations cannot be compared across records. Inspect each profile's "
        "identity and status. Use card.plan_ligand_deck() for missing assay and site records."
    ),
    "missing_ligand_identities": (
        "Some tested forms or site ligands lack a verified chemical identity. "
        "Use sabueso.plan_ligand_deck(answer) to select missing_ligand_refs by endpoint. "
        "Check other_unresolved_refs for records requiring a separate input."
    ),
    "conflicting_ligand_identities": (
        "Different identities were reported for the same record. Inspect conflicting_refs."
    ),
    "unverified_ligand_observations": (
        "Some assays or sites could not be verified against their original statements."
    ),
    "binding_annotations_without_ligand_identity": (
        "The retained annotations do not identify a ligand that can be listed. "
        "Read annotated_binding_sites for the reported labels."
    ),
    "no_kd_or_ki_in_retained_measurements": (
        "None of the retained measurements reports Kd or Ki. "
        "Read ligand_measurements for the reported endpoints."
    ),
    "BigSolDB_not_configured": "This read requires a supported PubChem CID and a BigSolDB snapshot supplied with bigsoldb_client.",
    "partition_not_configured": "Supply partition_client and its PubChem structure client to check the experimental octanol/water table.",
    "sampl7_not_configured": "Supply sampl7_client with its PubChem structure client to check the SAMPL7 table.",
    "pka_not_configured": "Supply partition_client, sampl7_client or both to read reported pKa values.",
    "pka_incomplete_sources": "Some requested pKa sources could not be fully checked. Inspect coverage by source.",
    "sampl7_pka_release_not_queried": "The offline capture lacks the required SAMPL7 pKa inputs.",
    "sampl7_pka_release_unavailable": "The SAMPL7 pKa files could not be read and verified.",
    "stability_release_not_queried": "The offline capture lacks the required SAMPL7 tables.",
    "stability_release_unavailable": "The SAMPL7 tables could not be read and verified.",
    "openadmet_not_configured": "Supply openadmet_client with its PubChem structure client to read ExpansionRx measurements.",
    "expansion_release_not_queried": "The offline capture lacks the required OpenADMET raw table.",
    "expansion_release_unavailable": "The OpenADMET raw table could not be read and verified.",
    "expansion_not_stated": "The assigned ExpansionRx rows have no measurement for this property.",
    "clearance_release_not_queried": "The offline capture lacks the required OpenADMET raw table.",
    "clearance_release_unavailable": "The OpenADMET raw table could not be read and verified.",
    "clearance_not_stated": "The matched rows have no reported clearance for the requested species.",
    "solubility_release_not_queried": "The required solubility tables are absent from the offline capture.",
    "solubility_release_unavailable": "The required solubility tables could not be read and verified.",
    "solubility_not_stated": "The matched compound has no reported kinetic solubility.",
    "partition_card_identity_missing": "The Card lacks consistent PubChem support for the CID, standard InChIKey and isomeric SMILES.",
    "partition_identity_unchecked": "The deposited SMILES still needs a successful PubChem lookup. Candidate rows remain unassigned.",
    "partition_identity_unconfirmed": "PubChem did not confirm the Card CID alone for the deposited SMILES. Candidate rows remain unassigned.",
    "partition_release_unavailable": "The pinned octanol/water release could not be read and verified.",
    "partition_release_not_queried": "This offline reading has no available capture of the required octanol/water release.",
    "partition_no_matching_graph": "No deposited SMILES matched this isomeric graph in the checked release.",
    "pubchem_cid_not_recorded": "The Card lacks a PubChem CID for this lookup.",
    "pubchem_cid_conflicting": "Inspect the conflicting pubchem_cid alternatives before reading this property.",
    "pubchem_cid_support_not_recorded": "The retained PubChem CID lacks supporting statements.",
    "pubchem_cid_invalid": "The retained identifier is not a positive PubChem CID.",
    "molar_concentration_not_stated": "Check solubility for the original mole fractions under these conditions.",
    "supplied_record_only": "Read supplied_sequence for the submitted FASTA record.",
    "explicit_pdb_assembly_context_required": "Supply a PDB entry to inspect deposited assemblies.",
    "no_matching_conditions": "The selected conditions excluded the available measurements.",
}


def request_gaps(card, coverage):
    """Match unsuccessful requests to their area, including multi-route sources."""
    from .knowledge_state import _protein_enrichments

    missed = [
        r
        for r in card.quality.get("enrichments") or ()
        if r.get("status") in {"not_queried", "not_applicable", "error", "partial"}
        or r.get("truncated")
    ]
    if not missed:
        return ()
    matches = {(area, source): match for area, source, match in _protein_enrichments()}
    gaps = []
    for i, row in enumerate(coverage):
        match = matches.get((row.get("area"), row.get("source")))
        # An area with several targets can contain both data and a replay miss.
        # Preserve the area's reported state and retain the individual gaps.
        if not match:
            continue
        for request in missed:
            if all(request.get(k) == v for k, v in match.items()):
                gaps.append(
                    {
                        "coverage_index": i,
                        "area": row["area"],
                        "source": row["source"],
                        "status": request.get("status"),
                        **{
                            k: request[k]
                            for k in (
                                "reason",
                                "detail",
                                "identifier",
                                "structure",
                                "target",
                                "truncated",
                            )
                            if request.get(k)
                        },
                    }
                )
    return tuple(gaps)


def _by_state(answer):
    # A source can have several areas with different outcomes. Entries for
    # deposited assemblies identify the individual deposit instead of a source.
    groups = {}
    for row in answer.coverage:
        label = row.get("source") or row.get("subject") or row.get("structure_ref")
        if not label:
            continue
        state = row.get("state") or row.get("status")
        if not state:
            # Single-source readers can carry just a count or a failure reason.
            state = answer.status if len(answer.coverage) == 1 else "unknown_coverage"
        group = groups.setdefault(state, [])
        if label not in group:
            group.append(label)
    return groups


for _suffix in (
    "identity_unchecked",
    "identity_unconfirmed",
    "card_identity_missing",
    "no_matching_graph",
):
    _REASONS["solubility_" + _suffix] = _REASONS["partition_" + _suffix]
    _REASONS["stability_" + _suffix] = _REASONS["partition_" + _suffix]
    _REASONS["sampl7_pka_" + _suffix] = _REASONS["partition_" + _suffix]
    _REASONS["clearance_" + _suffix] = _REASONS["partition_" + _suffix]
    _REASONS["expansion_" + _suffix] = _REASONS["partition_" + _suffix]


def _pka_summary(report):
    groups = report["groups"]
    numbers = list(dict.fromkeys(g["reported_value"] for g in groups))
    labels = list(dict.fromkeys(g["type"] for g in groups))
    statements = ["Reported pKa " + ", ".join(numbers) + "."]
    if len(labels) > 1:
        statements.append(
            "Source labels differ across rows (" + ", ".join(labels) + ")."
        )
    if missing := report["missing_reference_rows"]:
        statements.append(
            "Rows without a pKa reference code include "
            + ", ".join(map(str, missing))
            + "."
        )
    if any(len(group["rows"]) > 1 for group in groups):
        statements.append("Repeated rows may describe the same measurement.")
    statements.append(
        "The deposit leaves the species and dissociation step unspecified."
    )
    return statements


def explain(answer):
    """Keep the reader's decision separate from coverage of individual areas."""
    from .property_catalog import describe
    from .property_guidance import next_steps

    groups = _by_state(answer)
    unchecked = groups.get("not_queried", [])
    summary = [_MESSAGES.get(answer.status, f"The reader returned {answer.status}.")]
    if answer.reason in _REASONS:
        summary.append(_REASONS[answer.reason])
    if answer.property_name == "intrinsic_solubility" and answer.value:
        summary.append(
            "SAMPL7 reports estimates from the general solubility equation using melting point and logP."
        )
    if answer.property_name == "chemical_stability" and answer.value:
        import pyunitwizard as puw

        for item in answer.value:
            hours = puw.get_value(item["duration"], to_unit="hour")
            medium = item["medium"]
            if item["pancreatin"] is False:
                medium += " without pancreatin"
            summary.append(
                f"For {item['compound_id']}, {item['reported_value']}% remained after {hours:g} h "
                f"at {item['reported_temperature']} in {medium}. "
                f"SAMPL7 labels the column pH {item['reported_ph']}. "
                f"The method gives a buffer range of pH {item['reported_buffer_ph_range']}."
            )
        summary.append("A single endpoint does not establish a half-life.")
    if answer.property_name in {
        "fraction_unbound",
        "caco2_permeability",
        "caco2_efflux_ratio",
    }:
        for item in answer.value or []:
            label = item["endpoint"]
            if "matrix" in item:
                label = "mouse " + item["matrix"].replace("_", " ")
            summary.append(
                f"{item['compound_id']} reports {label} {item['reported_value'].strip()} {item['reported_unit']}."
            )
            if item.get("review"):
                summary.append("The strict upper bound at zero needs source review.")
        for scope in answer.coverage:
            if gaps := scope.get("missing_cells"):
                summary.append(
                    "Blank cells include "
                    + ", ".join(
                        f"{cell['column']} (row {cell['row']})" for cell in gaps
                    )
                    + "."
                )
    if answer.property_name == "microsomal_clearance":
        for item in answer.value or []:
            summary.append(
                f"{item['compound_id']} reports {item['species']} liver microsomal "
                f"CLint {item['reported_value'].strip()} {item['reported_unit']}."
            )
            if item.get("review"):
                summary.append("The strict upper bound at zero needs source review.")
        for scope in answer.coverage:
            if missing := scope.get("missing_cells"):
                summary.append(
                    "Blank clearance cells include "
                    + ", ".join(
                        f"{cell['species']} (row {cell['row']})" for cell in missing
                    )
                    + "."
                )
        if answer.value:
            summary.append(
                "The release does not specify the scaling method or a half-life."
            )
    if answer.property_name == "kinetic_solubility":
        for item in answer.value or []:
            if item.get("limit") is not None:
                summary.append(
                    f"{item['compound_id']} reports a strict limit of {item['reported_value'].strip()} µM."
                )
        for scope in answer.coverage:
            if missing := scope.get("missing_value_rows"):
                summary.append(
                    "Rows without a kinetic solubility value include "
                    + ", ".join(map(str, missing))
                    + "."
                )
    if answer.property_name == "pka":
        for scope in answer.coverage:
            report = scope.get("reporting") or {}
            if report.get("rule") == "partition_pka_reporting@1":
                summary.extend(_pka_summary(report))
        for item in answer.value or []:
            if "reported_error" not in item:
                continue
            if item["relation"] == ">":
                summary.append(
                    f"{item['compound_id']} reports a strict lower bound of pKa {item['reported_value']}."
                )
            else:
                summary.append(
                    f"{item['compound_id']} reports mean pKa {item['reported_value']} "
                    f"with standard error {item['reported_error']}."
                )
            if item["extrapolation"]:
                summary.append(
                    "The authors extrapolated to zero methanol with the Yasuda-Shedlovsky method."
                )
            summary.append(
                "The result does not identify a microscopic transition or site."
            )
    if answer.property_name == "logp" and answer.value:
        methods = {
            (source.name, answer.value[index].get("method"))
            for source in answer.sources
            for index in source.item_indices
        }
        if ("ChEMBL", "ALogP") in methods:
            summary.append("ChEMBL ALogP is calculated for the parent compound.")
        if ("PubChem", "XLogP3") in methods:
            summary.append("PubChem XLogP3 is a calculated estimate.")
    if (
        answer.reason
        in (
            "BigSolDB_not_configured",
            "partition_not_configured",
            "pka_not_configured",
            "sampl7_not_configured",
            "openadmet_not_configured",
        )
        and answer._guidance
        and "read_options" in answer._guidance
    ):
        summary.append(_REASONS["pubchem_cid_not_recorded"])
    if unchecked:
        labels = ", ".join(unchecked[:5])
        if len(unchecked) > 5:
            labels += f" and {len(unchecked) - 5} more"
        summary.append(f"Unchecked areas remain for {labels}.")
    if answer.status == "not_stated" and unchecked:
        summary.append("This leaves the question open beyond the checked scope.")
    if answer.request_gaps:
        names = dict.fromkeys(
            gap["source"] for gap in answer.request_gaps if gap["status"] != "not_found"
        )
        if names:
            summary.append(f"Recorded requests had gaps for {', '.join(names)}.")
        for gap in answer.request_gaps:
            if gap["status"] == "not_found":
                summary.append(
                    f"The recorded {gap['source']} lookup found no matching record."
                )
    scope, extra = [], {}
    if answer.property_name and unchecked:
        info = describe(answer.property_name)
        scope = info["enrichment_sources"]
        extra = info["additional_sources"]
    return {
        "rule": RULE,
        "property": answer.property_name,
        "status": answer.status,
        "reason": answer.reason,
        "summary": " ".join(summary),
        "cited_sources": list(dict.fromkeys(s.name for s in answer.sources)),
        "coverage_by_state": groups,
        "request_gaps": deepcopy(list(answer.request_gaps)),
        "unchecked_in_enrichment": [s for s in unchecked if s in scope],
        "unchecked_outside_enrichment": [s for s in unchecked if s not in scope],
        "separate_options": {s: extra[s] for s in unchecked if s in extra},
        "next_steps": next_steps([answer], {}, answer.reason),
    }
