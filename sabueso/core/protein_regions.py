"""Read reported annotations in the local group order of a verified molecular system."""

from collections import defaultdict
from copy import deepcopy
from dataclasses import replace

from sabueso._private.argdigest.argument.group_indices import digest_group_indices

from .errors import ArgumentError
from .ligand_selection import remap
from .ligand_site_scope import reference
from .molecular_query_native import coordinate_summary
from .oligomer import interface_scope

RULE = "native_protein_region@1"
FIELDS = (
    "reported_sites",
    "site_mutations",
    "interface_mutations",
    "ligand_site_links",
    "enzyme_activity",
)


def interface_positions(card):
    """Retain the checked UniProt axis and the reasons for excluded interfaces."""
    axis = reference(card)
    return [
        dict(
            interface_scope(card, axis, rel),
            partner=rel["object_ref"],
            relationship=deepcopy(rel),
            reference_assertion_ids=axis["source_assertion_ids"],
        )
        for rel in card.relationships("has_interface_with")
    ]


def _positions(row, identifier):
    if "positions" in row:
        if row.get("reference") == identifier:
            yield from row.get("positions") or ()
        return
    for site in row.get("binding_sites") or ():
        if site.get("reference") == identifier:
            yield from site.get("positions") or ()


def _narrow(answer, position, identifier):
    indices = [
        i
        for i, row in enumerate(answer.value or ())
        if position in _positions(row, identifier)
    ]
    return replace(
        answer,
        value=[answer.value[i] for i in indices] if answer.value is not None else None,
        sources=list(remap(answer.sources, indices)),
        binding={
            **(answer.binding or {}),
            "region": {
                "rule": RULE,
                "input_count": len(answer.value or ()),
                "selected_indices": indices,
                "reference_position": position,
            },
        },
        status="not_stated"
        if answer.status == "known" and not indices
        else answer.status,
        reason="no_mapped_overlap" if answer.value and not indices else answer.reason,
    )


def at_groups(query, group_indices):
    requested = digest_group_indices(group_indices)
    scope = query._scope
    if (
        scope is None
        or query._card_type not in (None, "protein")
        or query._ligand is not None
    ):
        raise ArgumentError(
            "Choose a molecular system and an unfiltered protein query."
        )
    found = defaultdict(list)
    wanted = set(requested)
    gaps = []
    selected = scope.selected_groups
    for i in dict.fromkeys(scope.indices):
        if query._bindings[i][1]["card_type"] != "protein":
            continue
        native = query._native_row(i, "protein", "both")
        subject, binding, state, _ = native
        coord = binding["coordinate"]
        if (
            subject is None
            or not coord
            or coord.get("projection_failure")
            or query._read("canonical_sequence", subject, True).value
            != coord["reference_sequence"]
        ):
            gaps.append(
                {
                    "molecule_index": i,
                    "status": state if not subject else "unmapped",
                    "reason": binding.get("reason")
                    or "verified_coordinate_map_required",
                }
            )
            continue
        pairs = [
            (group[0], position, group[1])
            for position, group in coord["groups"].items()
            if group is not None
            and group[0] in wanted
            and (selected is None or group[0] in selected)
        ]
        if not pairs:
            continue
        readings = {key: query._cell(key, native, "both", None) for key in FIELDS}
        interfaces = interface_positions(subject.value)
        for group, position, chain in pairs:
            found[group].append(
                {
                    "status": "mapped",
                    "molecule_index": i,
                    "chain_index": chain,
                    "protein_ref": subject.ref,
                    "reference": coord["identifier"],
                    "reference_position": position,
                    "coordinate": coordinate_summary(coord),
                    "interfaces": [
                        r for r in interfaces if position in (r["positions"] or ())
                    ],
                    "unmapped_interfaces": [
                        r for r in interfaces if r["status"] != "comparable"
                    ],
                    "interface_status": query._read("interfaces", subject, True).status,
                    **{
                        key: _narrow(answer, position, coord["identifier"])
                        for key, answer in readings.items()
                    },
                }
            )
    rows = []
    for group in requested:
        matches = found[group]
        if len(matches) == 1:
            reading = matches[0]
        elif len(matches) > 1:
            reading = {"status": "ambiguous"}
        elif selected is not None and group not in selected:
            reading = {"status": "outside_selection"}
        else:
            reading = {"status": "unmapped"}
        rows.append(
            deepcopy(
                {
                    "group_index": group,
                    "rule": RULE,
                    "unmapped_proteins": gaps,
                    **reading,
                }
            )
        )
    return rows


def review_interface(tile, entry, protein, comparison):
    """Keep mappings beside their inputs and avoid multiplying source measurements."""
    native = tile.get(**dict.fromkeys(tile.list_properties(), True), output="both")
    assembly_id = native["interface_context"].value["assembly_id"]
    assembly = entry.assembly(assembly_id).get(assembly_details=True, output="both")
    observations = protein.get(
        reported_sites=True,
        site_mutations=True,
        interface_mutations=True,
        output="both",
    )
    reference_id = "uniprot:" + comparison["reference"]["accession"]
    index = defaultdict(list)
    for field, answer in observations.items():
        for i, row in enumerate(answer.value or ()):
            for position in set(_positions(row, reference_id)):
                index[position].append({"property": field, "item_index": i})
    overlaps = [
        {
            "chain_id": chain["chain_id"],
            "position": row["position"],
            "positive_burial": row["positive_burial"],
            "items": deepcopy(index[row["position"]]),
        }
        for chain in comparison["chains"]
        for row in chain["matched"]
        if row["positive_burial"] != "neither" and row["position"] in index
    ]
    return {
        "rule": "interface_observation_overlap@1",
        "scope": "reference_position_only",
        "interface_ref": tile.pinned_ref(),
        "assembly": assembly,
        "interface": native,
        "comparison": comparison,
        "observations": observations,
        "overlaps": overlaps,
    }
