"""Index supported observations by position without changing their reference axes."""

from collections import defaultdict
from copy import deepcopy

from sabueso._private.argdigest.argument.positions import digest_positions
from sabueso._private.argdigest.argument.role import digest_role

from .errors import ArgumentError, StorageError
from .ligand_site_scope import reference
from .molecular_properties import PROPERTIES
from .molecular_query_native import coordinate_summary, place
from .protein_regions import FIELDS, _positions, interface_positions
from .protein_table import ProteinTable

RULE = "protein_position@1"
PAIRS = "paired_protein_positions@1"
LIVE = (*FIELDS, "interfaces", "site_effects")


class PositionTable(ProteinTable):
    """Ordered protein positions with full observations behind the compact preview."""

    def group_indices(self):
        """Return verified group indices in row order, including recorded repetitions.

        Indices reopened from a reading belong to its original molecular system.
        """
        result = []
        for row in self:
            if row["status"] == "placed":
                result.append(row["group_index"])
            elif row["status"] == "captured_groups":
                result.extend(row["captured_group_indices"])
        return result


def _table(rows, requested):
    table = PositionTable(rows)
    for row in table:
        sites = [
            o["value"] for o in row["observations"] if o["property"] == "reported_sites"
        ]
        labels = [s["site"] for s in sites]
        for obs in row["observations"]:
            if obs["property"] == "annotated_active_sites":
                labels.append("active")
            elif obs["property"] in ("binding_sites", "annotated_binding_sites"):
                labels.append("binding")
        row["sites"] = tuple(dict.fromkeys(labels)) or None
        row["site_ligands"] = (
            tuple(
                dict.fromkeys(
                    s["site_ligand_ref"] for s in sites if s["site_ligand_ref"]
                )
            )
            or None
        )
        row["annotations"] = (
            tuple(
                dict.fromkeys(
                    o["property"]
                    for o in row["observations"]
                    if o["property"] != "reported_sites"
                )
            )
            or None
        )
    table._selection = {
        "rule": RULE,
        "property": "protein_positions",
        "positions": requested,
        "matched": sum(row["residue"] is not None for row in table),
        "group_indices": table.group_indices(),
        "summary": "Selected positions on the original protein axes."
        if table
        else "No protein in the selected input.",
        "next_steps": [],
        "inputs": [
            {
                key: row.get(key)
                for key in (
                    "protein_ref",
                    "reference_position",
                    "molecule_index",
                    "status",
                    "reason",
                )
            }
            for row in table
        ],
    }
    return table


def _interface_positions(item, sources, interfaces):
    """Only accept the original relationship behind this specific answer item."""
    ids = {source.assertion_id for source in sources}
    matches = [
        scope
        for scope in interfaces
        if scope["partner"] == item["partner_ref"]
        and ids.intersection(scope["source_assertion_ids"])
        and item
        == {"partner_ref": scope["partner"], **scope["relationship"]["qualifiers"]}
    ]
    if len(matches) != 1 or matches[0]["status"] != "comparable":
        return ()
    return matches[0]["positions"] or ()


def _index(card, axis, answers):
    """Keep indices and citations on the original answer, including compound effects."""
    found = defaultdict(list)
    active = set()
    coverage = {}
    for key in dict.fromkeys((*LIVE, *answers)):
        if key == "canonical_sequence":
            continue
        if key not in answers:
            coverage[key] = {"status": "not_captured"}
            continue
        answer = answers[key]
        rows = answer.value or ()
        by_item = defaultdict(list)
        for citation in answer.sources:
            for i in citation.item_indices:
                by_item[i].append(citation)
        interfaces = interface_positions(card) if key == "interfaces" and rows else ()
        unplaced = []
        for i, item in enumerate(rows):
            sources = by_item[i]
            if key == "interfaces":
                positions = _interface_positions(item, sources, interfaces)
                basis = "reported_interface"
            else:
                positions = set(_positions(item, axis["sequence_ref"]))
                basis = (
                    "reference_positions"
                    if "positions" in item
                    else "associated_binding_site"
                )
            if not positions or not sources:
                unplaced.append(i)
                continue
            if (
                key == "reported_sites" and item["site"] == "active"
            ) or key == "annotated_active_sites":
                active.update(positions)
            for position in positions:
                found[position].append(
                    {
                        "property": key,
                        "item_index": i,
                        "basis": basis,
                        "value": item,
                        "sources": sources,
                    }
                )
        coverage[key] = {
            "status": answer.status,
            "reason": answer.reason,
            "total": len(rows),
            "source_coverage": answer.coverage,
            "request_gaps": answer.request_gaps,
            "unplaced_indices": unplaced,
        }
    return found, sorted(active), coverage


def _reference(card, sequence):
    """Validate the declared accession, sequence, length and support together."""
    axis = reference(card)
    if axis["status"] == "comparable" and (
        sequence.status != "known"
        or not sequence.sources
        or sequence.value != card.get("sequence.primary.value")
        or {c.assertion_id for c in sequence.sources}
        != set(axis["source_assertion_ids"]["sequence.primary"])
    ):
        axis = {
            **axis,
            "status": "not_computed",
            "reason": "unverified_canonical_sequence",
        }
    return axis


def _project(row, binding, selected, sequence):
    coordinate = binding.get("coordinate")
    if (
        coordinate is None
        or coordinate["reference_sequence"] != sequence
        or coordinate["identifier"] != row["reference"]
    ):
        row.update(
            status="unmapped",
            reason=binding.get("reason")
            or binding.get("coordinate_status")
            or "verified_coordinate_map_required",
        )
        return
    item = {"reference": row["reference"], "positions": [row["reference_position"]]}
    place(item, binding, row["molecule_index"], selected)
    (placement,) = item["placements"]
    row.update(
        placement_rule=placement.pop("rule", None),
        coordinate=coordinate_summary(coordinate),
        **placement,
    )


def _rows(requested, card, pin, members, answers, *, binding=None, selected=None):
    sequence = answers["canonical_sequence"]
    axis = _reference(card, sequence)
    comparable = axis["status"] == "comparable"
    found, active, coverage = _index(card, axis, answers)
    positions = (
        (active if comparable and active else [None])
        if requested == "active"
        else requested
    )
    for position in positions:
        row = {
            "rule": RULE,
            "protein_ref": pin,
            "member_indices": members,
            "reference": axis["sequence_ref"],
            "reference_position": position,
            "residue": None,
            "reference_sources": sequence.sources,
            "sequence_versions": axis["sequence_versions"],
            "reference_assertion_ids": axis["source_assertion_ids"],
            "molecule_index": binding["molecule_index"] if binding else None,
            "binding": {k: v for k, v in binding.items() if k != "coordinate"}
            if binding
            else None,
            "group_index": None,
            "chain_index": None,
            "coverage": coverage,
            "observations": [],
            "reason": None,
        }
        if not comparable:
            row.update(status="unverified_reference", reason=axis["reason"])
        elif position is None:
            row.update(
                status="no_active_position",
                reason=(
                    answers.get("reported_sites") or answers["annotated_active_sites"]
                ).reason
                or "no_mapped_active_site",
            )
        elif position > axis["length"]:
            row.update(status="out_of_range", reason="beyond_reference_sequence")
        else:
            row.update(
                status="reference_only",
                residue=sequence.value[position - 1],
                observations=found.get(position, []),
            )
            if binding is not None:
                _project(row, binding, selected, sequence.value)
        yield deepcopy(row)


def _axes(query):
    if query._scope is None:
        for subject in query._subjects:
            if subject.kind == "protein":
                yield subject, None, None, (subject.position,)
    else:
        for index in query._scope.indices:
            if query._bindings[index][1]["card_type"] == "protein":
                yield query._native_row(index, "protein", "both")


def at_positions(query, requested):
    """Preserve member or native copy order, then the caller's position order."""
    if (
        query._tile_axis
        or query._kind not in (None, "protein")
        or query._ligand is not None
    ):
        raise ArgumentError(
            "Choose an unfiltered protein query for reference positions."
        )
    selected = query._scope.selected_groups if query._scope is not None else None
    rows = []
    for native in _axes(query):
        subject, binding, status, members = native
        if subject is None:
            for position in [None] if requested == "active" else requested:
                rows.append(
                    {
                        "rule": RULE,
                        "status": status,
                        "reason": binding.get("reason")
                        or "protein_assignment_required",
                        "reference_position": position,
                        "reference": None,
                        "protein_ref": None,
                        "member_indices": members,
                        "molecule_index": binding["molecule_index"],
                        "candidate_refs": binding["candidate_refs"],
                        "binding": deepcopy(
                            {k: v for k, v in binding.items() if k != "coordinate"}
                        ),
                        "group_index": None,
                        "chain_index": None,
                        "residue": None,
                        "observations": [],
                        "reference_sources": [],
                        "coverage": {},
                    }
                )
            continue
        answers = {
            key: query._cell(key, native, "both", None)
            for key in ("canonical_sequence", *LIVE)
        }
        rows.extend(
            _rows(
                requested,
                subject.value,
                subject.ref,
                members,
                answers,
                binding=binding,
                selected=selected,
            )
        )
    return _table(rows, requested)


def _captured_groups(reading, role):
    """Index the actual group requests. Missing requests say nothing about the model."""
    groups = reading._deck.meta.get("groups")
    if groups is None:
        return None
    result = defaultdict(list)
    expected = getattr(reading._packet.query, role)
    for index, group in enumerate(groups):
        if group["status"] == "mapped" and group["role"] == role:
            if group.get("reference") != expected:
                raise StorageError("A saved group references a different protein axis.")
            result[group["reference_position"]].append(
                {
                    "item_index": index,
                    **{
                        k: group[k]
                        for k in ("molecule_index", "chain_index", "group_index")
                    },
                }
            )
    return result


def saved_positions(reading, positions, role):
    requested = digest_positions(positions)
    role = digest_role(role)
    available = reading.list_properties()
    if "canonical_sequence" not in available:
        raise ArgumentError(
            "Capture canonical_sequence=True to read reference positions."
        )
    if requested == "active" and {
        "reported_sites",
        "annotated_active_sites",
    }.isdisjoint(available):
        raise ArgumentError(
            "Capture reported_sites=True to select annotated active sites."
        )
    keys = [
        "canonical_sequence",
        *(
            key
            for key in available
            if key == "interfaces" or PROPERTIES[key].positional
        ),
    ]
    answers = reading.get(role=role, output="both", **dict.fromkeys(keys, True))
    if len(keys) == 1:
        answers = {keys[0]: answers}
    pin = reading._packet.entities[role]["ref"]
    card = reading._cards_by_pin[pin]
    members = tuple((reading.role_indices or {}).get(role, ()))
    groups = _captured_groups(reading, role)
    rows = list(_rows(requested, card, pin, members, answers))
    for row in rows:
        row["role"] = role
        row["captured_groups"] = (
            None
            if groups is None
            else deepcopy(groups.get(row["reference_position"], []))
            if row["residue"]
            else []
        )
        if row["captured_groups"]:
            row["captured_group_indices"] = tuple(
                match["group_index"] for match in row["captured_groups"]
            )
            row["status"] = "captured_groups"
    return _table(rows, requested)


def paired_positions(reading):
    """Only the declared mapping relates the two reference axes."""
    from .reading_inputs import declared_position_map

    if declared_position_map(reading) is None:
        raise ArgumentError(
            "Capture two proteins with an explicit residue_map to pair positions."
        )
    mapping = reading._deck.meta["comparison"]["card_diff"]["residue_map"]
    pairs = mapping["pairs"]
    table = ProteinTable()
    if pairs:
        subject = saved_positions(reading, [p[0] for p in pairs], "subject")
        comparator = saved_positions(reading, [p[1] for p in pairs], "comparator")
        for left, right in zip(subject, comparator, strict=True):
            pair = {
                "rule": PAIRS,
                "basis": mapping["basis"],
                "scientific_correspondence_validated": False,
                "subject": left,
                "comparator": right,
            }
            for role, point in (("subject", left), ("comparator", right)):
                pair[role + "_label"] = (
                    f"{point['residue'] or '?'}{point['reference_position']}"
                )
                pair[role + "_sites"] = point["sites"]
            table.append(pair)
    table._selection = {
        "rule": PAIRS,
        "property": "paired_positions",
        "matched": len(table),
        "residue_map": deepcopy(mapping),
        "summary": "Explicit position pairs on the two protein axes."
        if table
        else "Empty supplied position map.",
        "next_steps": [],
        "inputs": [{"status": mapping["basis"]}],
    }
    return table
