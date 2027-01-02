"""Source-backed assembly inventory before coordinate loading or ranking."""

from collections import Counter, defaultdict
from dataclasses import asdict

from sabueso.mappings.rcsb_structures import _construct, _entities
from sabueso.tools.db import rcsb
from sabueso.tools.tile import pdb_tile

from . import assembly_operations_v1 as operations
from .card_find_in import _operator_state
from .errors import ArgumentError, ConnectorError, RecordNotFoundError, ResolverError
from .structures import merge_ranges

RULE = "assembly_candidates@1"


def _observation(status, value=None, reason=None):
    return {"status": status, "value": value, "reason": reason}


def _ranges(row, accession, reference, atoms, header_spans):
    spans = row["regions"].get(accession, [])
    sequence = row["sequence"]
    if not spans or not reference or not sequence:
        return _observation("not_stated"), _observation("not_stated")
    previous_entity = previous_reference = 0
    for entity, canonical, length in sorted(spans):
        if (
            any(type(value) is not int for value in (entity, canonical, length))
            or length < 1
            or not previous_entity < entity <= len(sequence) - length + 1
            or not previous_reference < canonical <= len(reference) - length + 1
        ):
            conflict = _observation("conflicting", reason="invalid_alignment_spans")
            return conflict, conflict
        previous_entity, previous_reference = (
            entity + length - 1,
            canonical + length - 1,
        )
    if header_spans is None:
        return _observation("unavailable"), _observation("unavailable")
    if set(header_spans) != set(spans):
        conflict = _observation(
            "conflicting", reason="archive_and_rcsb_alignment_spans_differ"
        )
        return conflict, conflict
    differences = _construct([row], accession, reference)["sequence_differences"]
    if atoms is None:
        return _observation("unavailable"), _observation("acquired", differences)
    observed = [
        [canonical + offset, canonical + offset]
        for entity, canonical, length in spans
        for offset in range(length)
        if entity + offset in atoms
    ]
    return _observation("acquired", merge_ranges(observed)), _observation(
        "acquired", differences
    )


def _archive_spans(header, entity, author, accession):
    if not header or len(author) != 1:
        return None
    refs = {
        row["id"]
        for row in header.get("struct_ref", ())
        if row.get("entity_id") == entity
        and row.get("db_name") == "UNP"
        and row.get("pdbx_db_accession") == accession
        and not row.get("pdbx_db_isoform")
    }
    if len(refs) != 1:
        return None
    try:
        spans = []
        for row in header.get("struct_ref_seq", ()):
            if row.get("ref_id") not in refs or row.get("pdbx_strand_id") != author[0]:
                continue
            entity_start, reference_start = (
                int(row["seq_align_beg"]),
                int(row["db_align_beg"]),
            )
            length = int(row["seq_align_end"]) - entity_start + 1
            if (
                row.get("pdbx_db_accession") != accession
                or length != int(row["db_align_end"]) - reference_start + 1
            ):
                return None
            spans.append((entity_start, reference_start, length))
        return spans or None
    except (TypeError, ValueError, KeyError):
        return None


def _inventory(entry, accession, reference):
    graph, *headers = entry.sources
    inventory = entry.inventory
    header = (
        headers[0]["record"]["categories"]
        if headers and inventory["status"] == "complete"
        else {}
    )
    schemes, modifications = defaultdict(list), defaultdict(list)
    for row in header.get("pdbx_poly_seq_scheme", ()):
        schemes[row["asym_id"]].append(row)
    for row in header.get("pdbx_struct_mod_residue", ()):
        modifications[row.get("label_asym_id")].append(row)
    polymers = {row["polymer_entity"]: row for row in _entities(graph["record"])}
    by_label = defaultdict(list)
    for entity in inventory["entities"]:
        for instance in entity["instances"]:
            label = instance["asym_id"]
            member = {
                "entity_id": entity["entity_id"],
                "kind": entity["kind"],
                "polymer_type": entity.get("polymer_type"),
                "component_id": entity["component_id"],
                "auth_asym_ids": instance["auth_asym_ids"],
                "locators": entity["locators"],
            }
            if entity["kind"] == "polymer":
                ids = set(entity["uniprot_ids"])
                member["uniprot_ids"] = sorted(ids)
                if accession is not None:
                    member["target"] = (
                        "matched"
                        if ids == {accession}
                        else "conflicting"
                        if accession in ids
                        else "different_accession"
                        if ids
                        else "not_stated"
                    )
                member["modified_residues"] = (
                    _observation("acquired", modifications[label])
                    if header
                    else _observation("unavailable")
                )
                row = polymers.get(entity["entity_id"])
                if member.get("target") == "matched" and row is not None:
                    scheme = schemes[label]
                    atoms = (
                        {int(r["seq_id"]) for r in scheme if r.get("pdb_mon_id")}
                        if scheme
                        else None
                    )
                    observed, differences = _ranges(
                        row,
                        accession,
                        reference,
                        atoms,
                        _archive_spans(
                            header,
                            entity["entity_id"],
                            instance["auth_asym_ids"],
                            accession,
                        ),
                    )
                    member.update(
                        target_alignment=_observation(
                            "source_reported"
                            if row["regions"].get(accession)
                            else "not_stated",
                            [
                                aligned
                                for aligned in entity["alignments"]
                                if aligned["reference_database_accession"] == accession
                            ],
                        ),
                        observed_ranges=observed,
                        sequence_differences=differences,
                    )
            by_label[label].append(member)
    return by_label


def _plans(rows, assembly_id, budget):
    if not isinstance(rows, list) or not rows:
        return None
    plans = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            return None
        labels, expression = row.get("asym_id_list"), row.get("oper_expression")
        if (
            str(row.get("assembly_id")) != assembly_id
            or not isinstance(labels, list)
            or not labels
            or not all(isinstance(label, str) and label for label in labels)
            or not isinstance(expression, str)
        ):
            return None
        if budget is not None and len(expression) > budget:
            raise ArgumentError(
                "Assembly operators exceed operation_budget.",
                argument="operation_budget",
            )
        plan = operations.parse(expression)
        if plan["status"] != "parsed":
            return None
        count = operations.expansion_count(plan, budget)
        cost = len(labels) * (count + operations.tuple_text_bound(plan, count))
        if budget is not None and cost > budget:
            raise ArgumentError(
                "Assembly occurrences exceed operation_budget.",
                argument="operation_budget",
            )
        if budget is not None:
            budget -= cost
        plans.append((index, labels, plan))
    return plans, budget


def _candidate(tile, assembly_id, labels, inventory_status, budget):
    assembly = tile.assembly(assembly_id)
    field = assembly.fields["declaration"]
    declaration = field["value"]
    result = {
        "assembly_id": assembly_id,
        "assembly_ref": assembly.pinned_ref(),
        "declaration": declaration,
        "sources": assembly.source_assertions,
        "occurrences": [],
    }
    plans = _plans(declaration.get("pdbx_struct_assembly_gen"), assembly_id, budget)
    if plans is None:
        return {
            **result,
            "status": "incomplete",
            "ligands": _observation("unavailable", reason="generator_unavailable"),
            "target_copies": _observation(
                "unavailable", reason="generator_unavailable"
            ),
        }, budget
    plans, budget = plans
    operators = defaultdict(list)
    for row in declaration.get("pdbx_struct_oper_list") or ():
        if isinstance(row, dict) and isinstance(row.get("id"), str):
            operators[row["id"]].append(_operator_state(row))
    seen = Counter()
    for generator, component_labels, plan in plans:
        for operator_ids in operations.expand(plan):
            states = [operators[identifier] for identifier in operator_ids]
            operation = (
                "conflicting"
                if any(len(state) > 1 or state == ["conflicting"] for state in states)
                else "unavailable"
                if any(not state or state == ["unresolved"] for state in states)
                else "identity"
                if all(state == ["identity"] for state in states)
                else "transformed"
                if len(states) == 1
                else "composite"
            )
            for position, label in enumerate(component_labels):
                members = labels[label]
                result["occurrences"].append(
                    {
                        "label_asym_id": label,
                        "operator_ids": list(operator_ids),
                        "operation": operation,
                        "generator_index": generator,
                        "component_index": position,
                        "member_status": "acquired"
                        if len(members) == 1
                        else "conflicting"
                        if members
                        else "unavailable",
                        "member": members[0] if len(members) == 1 else None,
                    }
                )
                seen[label, tuple(operator_ids)] += 1
    occurrences = result["occurrences"]
    target_members = [
        row
        for row in occurrences
        if row["member"] and row["member"].get("target") == "matched"
    ]
    ligands = [
        r
        for r in occurrences
        if r["member"] and r["member"]["kind"] in {"non-polymer", "branched"}
    ]
    if any(count > 1 for count in seen.values()) or any(
        r["operation"] == "conflicting" or r["member_status"] == "conflicting"
        for r in occurrences
    ):
        status = "conflicting"
    elif (
        inventory_status != "complete"
        or any(
            r["operation"] == "unavailable" or r["member_status"] != "acquired"
            for r in occurrences
        )
        or any(
            not r["member"]["component_id"] and r["member"]["kind"] == "non-polymer"
            for r in ligands
        )
    ):
        status = "incomplete"
    else:
        status = "acquired"
    return {
        **result,
        "status": status,
        "target_copies": _observation(
            status
            if status != "acquired"
            else "incomplete"
            if any(
                row["member"]
                and row["member"].get("target") in {"not_stated", "conflicting"}
                for row in occurrences
            )
            else "acquired"
            if target_members
            else "absent",
            len(target_members),
        ),
        "ligands": _observation(
            status if status != "acquired" else "acquired" if ligands else "absent",
            ligands,
        ),
    }, budget


def _describe_entry(entry, accession, reference, budget, *, tile=None):
    """Read deposited assemblies with optional exact Card alignment."""
    from sabueso.tools._pdb_assembly_tiles import _declarations

    if tile is None:
        tile = pdb_tile(entry)
    inventory = entry.inventory
    item = {"assemblies": []}
    item.update(
        entry_ref=tile.pinned_ref(),
        entry_revision=tile.revision,
        construct_differences=tile.construct_differences(),
        experiment={
            name: tile.fields[name]
            for name in ("methods", "resolution", "citation")
            if name in tile.fields
        },
        inventory_status=inventory["status"],
        inventory_reason=inventory["reason"],
        sources=[
            {
                "name": source["source"],
                "kind": source["kind"],
                "query": source["query"],
                "retrieved_at": source["retrieved_at"],
                "sha256": source["record"].get("sha256"),
            }
            for source in entry.sources
        ],
    )
    labels = _inventory(entry, accession, reference)
    rows = tile.fields.get("assemblies", {}).get("value")
    declarations = list(_declarations(rows))
    counts = Counter(assembly_id for _, assembly_id, _ in declarations)
    for assembly_id in counts:
        try:
            candidate, budget = _candidate(
                tile, assembly_id, labels, inventory["status"], budget
            )
        except ResolverError:
            candidate = {
                "assembly_id": assembly_id,
                "status": "conflicting",
                "reason": "duplicate_assembly_id",
            }
        item["assemblies"].append(candidate)
    item["status"] = (
        "not_stated"
        if rows is None
        else "incomplete"
        if len(declarations) != len(rows)
        else "conflicting"
        if any(row["status"] == "conflicting" for row in item["assemblies"])
        else "incomplete"
        if any(row["status"] == "incomplete" for row in item["assemblies"])
        else "acquired"
    )
    return tile, item, budget


def assembly_candidates(
    card, structure_ref, client, operation_budget, assembly_claims=()
):
    from sabueso._private.argdigest.argument.assembly_claims import (
        digest_assembly_claims,
    )
    from sabueso._private.argdigest.argument.operation_budget import (
        digest_operation_budget,
    )
    from sabueso._private.argdigest.argument.structure_ref import digest_structure_ref

    from .assembly_corroboration import attach

    structure_ref = digest_structure_ref(structure_ref)
    budget = digest_operation_budget(operation_budget)
    prefix = "sabueso:protein:uniprot:"
    if not card.id or not card.id.startswith(prefix):
        raise ArgumentError(
            "Assembly candidates require an exact UniProt protein Card."
        )
    accession = card.id.removeprefix(prefix)
    reference = card.get(canonical_sequence=True, output="both")
    linked = defaultdict(list)
    for relationship in card.relationships("has_structure"):
        ref = relationship["object_ref"]
        if relationship["subject_ref"] == f"uniprot:{accession}" and ref.startswith(
            "pdb:"
        ):
            linked[ref].append(relationship)
    if structure_ref is not None and structure_ref not in linked:
        raise ArgumentError(
            "The PDB entry is not linked to this Card.", argument="structure_ref"
        )
    claims = digest_assembly_claims(assembly_claims)
    claim_index = defaultdict(list)
    for index, claim in enumerate(claims):
        key = (
            claim["structure_ref"],
            tuple(claim["entry_revision"]),
            claim["assembly_id"],
        )
        claim_index[key].append(index)
    attached = set()
    entries = []
    for ref in [structure_ref] if structure_ref else linked:
        item = {
            "structure_ref": ref,
            "card_relationships": linked[ref],
            "assemblies": [],
        }
        entries.append(item)
        try:
            entry = rcsb.explore_entry(ref, scope="deposited", client=client)
        except (ConnectorError, RecordNotFoundError) as exc:
            item.update(
                status="absent"
                if isinstance(exc, RecordNotFoundError)
                else "unavailable",
                reason=str(exc),
            )
            continue
        tile, description, budget = _describe_entry(
            entry, accession, reference.value, budget
        )
        item.update(description)
        for candidate in item["assemblies"]:
            assembly_id = candidate["assembly_id"]
            if "occurrences" in candidate:
                selected = claim_index.get(
                    (ref, tuple(tile.revision or ()), assembly_id), ()
                )
                if selected:
                    corroborated = attach(
                        tile.assembly(assembly_id),
                        [claims[index] for index in selected],
                        candidate["occurrences"],
                        candidate["status"] == "acquired",
                    )
                    candidate.update(
                        assembly_ref=corroborated.pinned_ref(),
                        assembly_tile=corroborated.to_dict(),
                        corroboration=corroborated.fields["assembly_corroboration"][
                            "value"
                        ],
                        sources=corroborated.source_assertions,
                    )
                    attached.update(selected)
    return {
        "rule": RULE,
        "card_ref": card.pinned_ref(),
        "reference": {
            "accession": accession,
            "sequence": reference.value,
            "status": reference.status,
            "sources": [asdict(source) for source in reference.sources],
        },
        "entries": entries,
        **(
            {
                "unplaced_assembly_claims": [
                    claim for index, claim in enumerate(claims) if index not in attached
                ]
            }
            if claims
            else {}
        ),
    }


def template_assemblies(entry, entity_id, operation_budget):
    """Resolve a PDB entity in its own archive scope without inventing a Card."""
    from .assembly_requests import budget

    _, description, _ = _describe_entry(entry, None, None, budget(operation_budget))
    entities = [
        item
        for item in entry.inventory["entities"]
        if item["entity_id"] == entity_id and item["kind"] == "polymer"
    ]
    entity = entities[0] if len(entities) == 1 else None
    description["entity"] = entity
    if entity is None:
        description["status"] = (
            "conflicting"
            if description["inventory_status"] == "complete"
            else "incomplete"
        )
        description["reason"] = "hit_polymer_entity_unresolved"
    for assembly in description["assemblies"]:
        assembly.pop("target_copies", None)
        copies = [
            i
            for i, occurrence in enumerate(assembly.get("occurrences", []))
            if occurrence["member"]
            and occurrence["member"]["entity_id"] == entity_id
            and occurrence["member"]["kind"] == "polymer"
        ]
        assembly["entity_occurrence_indices"] = copies
        state = assembly["status"]
        if not entity:
            state = description["status"]
        elif state == "acquired" and not copies:
            state = "absent"
        assembly["entity_copies"] = _observation(
            state, len(copies) if state in {"acquired", "absent"} else None
        )
    return description
