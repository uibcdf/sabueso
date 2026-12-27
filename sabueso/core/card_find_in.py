"""Locate source-bound deposited molecules and physically represented assemblies."""

import re
from collections import Counter, defaultdict

from . import assembly_operations_v1 as operations
from . import molecular_query_native as native
from .assembly_requests import DEFAULT_OPERATION_BUDGET
from .card_sequence_match import RULE as SEQUENCE_RULE
from .card_sequence_match import compare_copies
from .errors import ArgumentError, ConnectorError, RecordNotFoundError, ResolverError
from .molecular_properties import PropertyAnswer, _citations
from .oligomer import declaration_scope
from .quaternary_properties import _state
from .recorda_provenance import match_summary, record_output
from .source_assertion_store import SourceAssertionStore

RULE = "deposited_molecule_groups@2"
GLOBAL_OLIGOMER = re.compile(r"(?:(homo|hetero)\s+)?([1-9]\d{0,5})-mer")


def _references(card, subject):
    return list(
        dict.fromkeys(
            row["object_ref"]
            for row in card.relationships("has_structure")
            if isinstance(row.get("object_ref"), str)
            and row["object_ref"].startswith("pdb:")
            and declaration_scope(card, row, subject)["status"] == "comparable"
        )
    )


def _prove_reference(
    scope, system, structure_ref, client, *, tile=None, include_components=False
):
    from sabueso.tools.db import rcsb
    from sabueso.tools.tile import pdb_tile

    try:
        if tile is None:
            entry = rcsb.explore_entry(structure_ref, scope="deposited", client=client)
            tile = pdb_tile(entry)
        if tile.inventory["status"] != "complete":
            return None, None, "entry_inventory_incomplete"
        fetch = getattr(client, "fetch_coordinate_reference", None)
        if not callable(fetch):
            return None, None, "coordinate_reference_unavailable"
        reference = fetch(tile.subject_ref.split(":")[1])
        if (
            not isinstance(reference, bytes)
            or not 0 < len(reference) <= rcsb.COORDINATE_REFERENCE_BYTES
        ):
            return None, None, "coordinate_reference_unavailable"
        bound, reason = native.captured_coordinate_bindings(
            scope,
            system,
            reference,
            (tile,),
            capture_groups=False,
            include_deposited=not include_components,
            include_components=include_components,
        )
    except (ConnectorError, RecordNotFoundError, OSError, ValueError, KeyError):
        return None, None, "reference_unavailable"
    if reason is not None:
        return None, None, reason
    return tile, bound, None


def _tile_citations(tile, identifiers):
    return _citations(
        SourceAssertionStore(tile.source_assertions),
        dict.fromkeys(identifiers),
        tile.pinned_ref(),
    )


def _structural_support(tile, subject):
    return _tile_citations(
        tile,
        [
            identifier
            for row in tile.relationships()
            if row["predicate"] == "has_structure" and row["subject_ref"] == subject
            for identifier in row["source_assertion_ids"]
        ],
    )


def _polymer_components(tile):
    return {
        instance["asym_id"]: {
            "entity_id": entity["entity_id"],
            "author_chain_ids": instance.get("auth_asym_ids", []),
            "uniprot_ids": entity.get("uniprot_ids", []),
        }
        for entity in tile.inventory["entities"]
        if entity["kind"] == "polymer"
        for instance in entity["instances"]
    }


def _copy_info(molecule, binding, polymers):
    label = binding["label_asym_id"]
    return {
        "molecule_indices": [molecule],
        "label_asym_id": label,
        "author_chain_ids": polymers[label]["author_chain_ids"],
        "entity_id": polymers[label]["entity_id"],
        "coordinate_sha256": binding["file_sha256"],
    }


def _operator_state(operator):
    reported = operator.get("type")
    symmetry = operator.get("symmetry_operation")
    identity_xyz = (
        isinstance(symmetry, str) and "".join(symmetry.lower().split()) == "x,y,z"
    )
    if reported == "identity operation":
        return (
            "identity"
            if symmetry in (None, "", ".", "?") or identity_xyz
            else "conflicting"
        )
    if identity_xyz:
        return "identity" if reported in (None, "", ".", "?") else "conflicting"
    if isinstance(symmetry, str) and symmetry not in ("", ".", "?"):
        return "nonidentity"
    if reported in ("crystal symmetry operation", "point symmetry operation"):
        return "nonidentity"
    return "unresolved"


def _polymer_occurrences(generators, components, known_labels):
    """Expand only bounded original generator rows, preserving native order."""
    if not isinstance(generators, list) or not generators:
        return None
    occurrences = []
    for row in generators:
        if not isinstance(row, dict):
            return None
        labels = row.get("asym_id_list")
        expression = row.get("oper_expression")
        if (
            not isinstance(labels, list)
            or not labels
            or any(
                not isinstance(label, str) or label not in known_labels
                for label in labels
            )
            or not isinstance(expression, str)
            or len(expression) > DEFAULT_OPERATION_BUDGET
        ):
            return None
        plan = operations.parse(expression)
        if plan["status"] != "parsed":
            return None
        retained = [label for label in labels if label in components]
        budget = DEFAULT_OPERATION_BUDGET - len(occurrences)
        count = operations.expansion_count(plan, budget)
        if count * len(retained) > budget:
            return None
        if retained:
            tuples = [tuple(ids) for ids in operations.expand(plan)]
            occurrences.extend((label, ids) for label in retained for ids in tuples)
    return occurrences


def _conflicting_state(declaration, count, composition):
    parent = declaration.get("pdbx_struct_assembly") or {}
    reported = parent.get("oligomeric_count") if isinstance(parent, dict) else None
    if reported is not None and reported != count:
        return True
    for row in declaration.get("rcsb_struct_symmetry") or ():
        if not isinstance(row, dict) or row.get("kind") != "Global Symmetry":
            continue
        name = row.get("oligomeric_state")
        match = (
            GLOBAL_OLIGOMER.fullmatch(name.strip().lower())
            if isinstance(name, str)
            else None
        )
        if match:
            prefix, size = match.groups()
            if int(size) != count or (prefix and f"{prefix}meric" != composition):
                return True
    return False


def _assembly_outcome(
    tile, assembly_id, request, target, target_labels, components, layout
):
    assembly = tile.assembly(assembly_id)
    document = assembly.to_dict()
    declaration = document["fields"]["declaration"]["value"]
    citation_ids = document["fields"]["declaration"]["source_assertion_ids"]
    generators = declaration.get("pdbx_struct_assembly_gen")
    operators = declaration.get("pdbx_struct_oper_list")
    result = {
        "assembly_id": assembly_id,
        "assembly_ref": assembly.pinned_ref(),
        "structure_ref": tile.subject_ref,
        "declaration": declaration,
        "members": [],
        "source_assertion_ids": citation_ids,
    }
    citations = _tile_citations(assembly, citation_ids)
    known_labels = {
        instance["asym_id"]
        for entity in tile.inventory["entities"]
        for instance in entity["instances"]
    }
    occurrences = _polymer_occurrences(generators, components, known_labels)
    if occurrences is None:
        return {
            **result,
            "status": "unresolved",
            "reason": "generator_unavailable",
        }, citations
    labels = [label for label, _ in occurrences]
    expected = {label for label in labels if target in components[label]["uniprot_ids"]}
    if not expected:
        return {
            **result,
            "status": "absent",
            "reason": "target_outside_assembly",
        }, citations

    entities = {components[label]["entity_id"] for label in labels}
    count = len(labels)
    composition = "homomeric" if len(entities) == 1 else "heteromeric"
    result.update(
        subunit_count=count, composition="single_subunit" if count == 1 else composition
    )
    if _conflicting_state(declaration, count, result["composition"]):
        return {
            **result,
            "status": "conflicting",
            "reason": "declared_state_differs",
        }, citations
    if count != request["subunit_count"] or request["composition"] not in (
        None,
        result["composition"],
    ):
        return {
            **result,
            "status": "absent",
            "reason": "different_oligomeric_state",
        }, citations
    if len(set(occurrences)) != count:
        return {
            **result,
            "status": "conflicting",
            "reason": "repeated_deposited_occurrence",
        }, citations
    native_ops = defaultdict(list)
    if isinstance(operators, list):
        for operator in operators:
            if isinstance(operator, dict) and isinstance(operator.get("id"), str):
                native_ops[operator["id"]].append(_operator_state(operator))

    indices = []
    for label, ids in occurrences:
        states = [native_ops[identifier] for identifier in ids]
        options = layout[label]
        if (label in expected and len(components[label]["uniprot_ids"]) > 1) or any(
            len(state) > 1 or state == ["conflicting"] for state in states
        ):
            status = "conflicting"
        elif label in expected and label not in target_labels:
            status = "unresolved"
        elif any(not state or state == ["unresolved"] for state in states):
            status = "unresolved"
        elif any(state == ["nonidentity"] for state in states):
            status = "requires_generation" if len(ids) == 1 else "unresolved"
        elif len(options) != 1:
            status = "unresolved"
        else:
            status = "represented"
            indices.append(options[0])
        result["members"].append(
            {
                **components[label],
                "label_asym_id": label,
                "operator_ids": list(ids),
                "status": status,
                "molecule_index": options[0] if status == "represented" else None,
            }
        )
    problems = {member["status"] for member in result["members"]}
    for status in ("conflicting", "unresolved", "requires_generation"):
        if status in problems:
            return {**result, "status": status}, citations
    if len(set(indices)) != len(indices):
        return {
            **result,
            "status": "conflicting",
            "reason": "shared_native_molecule",
        }, citations
    return {
        **result,
        "status": "represented",
        "molecule_indices": sorted(indices),
    }, citations


def _locate(card, scope, system, requested, structure_ref, limit, rcsb_client):
    from sabueso.tools._pdb_assembly_tiles import _declarations
    from sabueso.tools.db import rcsb

    details = {"matches": [], "references": [], "assemblies": []}
    subject = (card.id or "").removeprefix("sabueso:protein:")
    if card.meta.get("entity_type") != "protein" or not subject.startswith("uniprot:"):
        return "unresolved", "unsupported_card_identity", [], details
    if not {"protein", "peptide"}.intersection(scope.types):
        return "absent", "no_protein_molecules", [], details
    if scope.msm.get(system, n_structures=True) != 1:
        return "unresolved", "single_coordinate_model_required", [], details
    refs = [structure_ref] if structure_ref else _references(card, subject)
    if not refs:
        return "unresolved", "no_deposited_references", [], details
    client = rcsb_client if rcsb_client is not None else rcsb.OnlineRCSBClient()
    if not callable(getattr(client, "fetch_coordinate_reference", None)):
        return "unresolved", "coordinate_reference_unavailable", [], details
    references = []
    for ref in refs[:limit]:
        tile, bindings, reason = _prove_reference(scope, system, ref, client)
        details["references"].append(
            {"structure_ref": ref, "status": reason or "verified"}
        )
        if tile is not None:
            references.append((tile, bindings))
    details["unexamined_references"] = refs[limit:]
    if not references:
        return "unresolved", "deposited_model_unverified", [], details
    if len(references) > 1:
        return "conflicting", "multiple_deposited_models", [], details

    ((tile, bindings),) = references
    polymers = _polymer_components(tile)
    copies = {
        molecule: binding
        for molecule, binding in bindings.items()
        if binding["identifier"] == subject and binding["label_asym_id"] in polymers
    }
    target_labels = {binding["label_asym_id"] for binding in copies.values()}
    accession = subject.removeprefix("uniprot:")
    details.update(structure_ref=tile.subject_ref, entry_revision=tile.revision)
    coverage = {
        binding["label_asym_id"]: binding["accession_coverage"]
        for binding in bindings.values()
        if "accession_coverage" in binding
    }
    if coverage:
        details["accession_coverage"] = coverage
    competing = defaultdict(list)
    for molecule, binding in sorted(bindings.items()):
        identifier = binding["identifier"]
        if (
            identifier
            and identifier != subject
            and binding["label_asym_id"] in polymers
        ):
            competing[identifier].append(_copy_info(molecule, binding, polymers))
    details["deposited_assignments"] = []
    competing_sources = []
    for identifier, observations in competing.items():
        citations = _structural_support(tile, identifier)
        if citations:
            competing_sources.extend(citations)
            details["deposited_assignments"].append(
                {
                    "identifier": identifier,
                    "copies": observations,
                    "source_assertion_ids": [
                        citation.assertion_id for citation in citations
                    ],
                }
            )
    support = _structural_support(tile, subject)
    if not copies or not support:
        if competing_sources:
            return (
                "conflicting",
                "deposited_accession_differs",
                competing_sources,
                details,
            )
        return "unresolved", "target_correspondence_unverified", support, details
    support.extend(competing_sources)
    reference = next(iter(copies.values()))
    details.update(
        coordinate_sha256=reference["file_sha256"],
        coordinate_rule=reference["rule"],
        entry_tile_ref=reference["tile_ref"],
    )
    if requested is None:
        details["matches"] = [
            _copy_info(molecule, binding, polymers)
            for molecule, binding in sorted(copies.items())
        ]
        unverified = sorted(
            label
            for label, item in polymers.items()
            if accession in item["uniprot_ids"] and label not in target_labels
        )
        if unverified:
            details["unverified_target_labels"] = unverified
            return "partial", "target_correspondence_incomplete", support, details
        return "found", None, support, details

    layout = defaultdict(list)
    for molecule, binding in bindings.items():
        layout[binding["label_asym_id"]].append(molecule)
    rows = tile.to_dict()["fields"].get("assemblies", {}).get("value")
    if not isinstance(rows, list) or not rows:
        return "unresolved", "assembly_declarations_unavailable", support, details
    ids = Counter(assembly_id for _, assembly_id, _ in _declarations(rows))
    if sum(ids.values()) != len(rows):
        details["assemblies"].append({"assembly_id": None, "status": "unresolved"})
    for assembly_id, count in ids.items():
        if count != 1:
            details["assemblies"].append(
                {"assembly_id": assembly_id, "status": "conflicting"}
            )
            continue
        try:
            result, citations = _assembly_outcome(
                tile, assembly_id, requested, accession, target_labels, polymers, layout
            )
        except (ArgumentError, RecordNotFoundError, ResolverError):
            details["assemblies"].append(
                {"assembly_id": assembly_id, "status": "unresolved"}
            )
            continue
        support.extend(citations)
        details["assemblies"].append(result)
    states = {result["status"] for result in details["assemblies"]}
    details["matches"] = sorted(
        (
            result
            for result in details["assemblies"]
            if result["status"] == "represented"
        ),
        key=lambda result: (result["molecule_indices"], result["assembly_id"]),
    )
    if details["matches"]:
        return (
            "partial" if states - {"represented", "absent"} else "found",
            None,
            support,
            details,
        )
    for status in ("conflicting", "unresolved", "requires_generation"):
        if status in states:
            return status, None, support, details
    return "absent", "no_matching_assembly", support, details


def find_in(
    card,
    system,
    oligomeric_state,
    output,
    match_by,
    sequence_criteria,
    structure_ref,
    limit,
    rcsb_client,
):
    from sabueso._private.argdigest.argument.match_by import digest_match_by
    from sabueso._private.argdigest.argument.oligomeric_state import (
        digest_oligomeric_state,
    )
    from sabueso._private.argdigest.argument.output import digest_output
    from sabueso._private.argdigest.argument.sequence_criteria import (
        digest_sequence_criteria,
    )
    from sabueso._private.argdigest.argument.structure_ref import digest_structure_ref

    digest_output(output)
    state = digest_oligomeric_state(oligomeric_state)
    mode = digest_match_by(match_by)
    criteria = digest_sequence_criteria(sequence_criteria)
    structure_ref = digest_structure_ref(structure_ref)
    if type(limit) is not int or limit < 1:
        raise ArgumentError("Expected a positive reference limit.", argument="limit")
    scope = native.NativeScope(system, "all", capture_groups=False)
    rule = RULE
    deposited = None
    if mode == "sequence":
        status, reason, sources, details = (
            "unresolved",
            None,
            [],
            {"matches": [], "references": [], "assemblies": []},
        )
    else:
        status, reason, sources, details = _locate(
            card,
            scope,
            system,
            _state(state) if state else None,
            structure_ref,
            limit,
            rcsb_client,
        )
        deposited = {"rule": RULE, "status": status, "reason": reason}
    details["match_by"] = mode
    if mode == "sequence" or (
        mode == "auto"
        and status in {"unresolved", "conflicting", "requires_generation"}
    ):
        local, local_sources, local_status, local_reason = compare_copies(
            card, scope, system, criteria
        )
        local.update(status=local_status, reason=local_reason)
        details["sequence"] = local
        sources.extend(local_sources)
        if mode == "sequence" or (
            status == "unresolved" and not state and local_status == "compatible"
        ):
            rule = SEQUENCE_RULE
            status, reason = local_status, local_reason
            if state and status == "compatible":
                status, reason = "unresolved", "assembly_membership_unverified"
            if not state:
                details["matches"] = [
                    row for row in local["copies"] if row["status"] == "compatible"
                ]
        elif status == "unresolved" and state and local_status == "compatible":
            details["deposited_reason"] = reason
            reason = "assembly_membership_unverified"
    groups = [item["molecule_indices"] for item in details["matches"]]
    subject_ref = card.pinned_ref() if output == "both" and card.id else None
    record_output(
        "match",
        match_summary,
        card,
        subject_ref,
        state,
        rule,
        status,
        reason,
        sources,
        details,
        deposited,
    )
    if output == "value":
        return groups
    if output == "source":
        return sources
    return PropertyAnswer(
        value=groups,
        sources=sources,
        status=status,
        coverage=details["references"],
        binding=details,
        subject_ref=subject_ref,
        reason=reason,
        selection_rule=rule,
    )
