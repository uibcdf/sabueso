"""Locate whole molecules on the input axis using local and source-backed selectors."""

import json
import re
from functools import cache
from numbers import Integral

from smonitor import signal

from sabueso._private.argdigest import arg_digest
from sabueso._private.argdigest.argument.output import digest_output
from sabueso._private.argdigest.argument.selection import digest_selection
from sabueso._private.argdigest.argument.structure_ref import digest_structure_ref
from sabueso.core import molecular_query_native as native
from sabueso.core.card import Card
from sabueso.core.errors import ArgumentError
from sabueso.core.molecular_properties import PropertyAnswer, _citations
from sabueso.core.recorda_provenance import (
    _citation,
    _sample,
    record_output,
    recorded_operation,
)
from sabueso.core.source_assertion_store import SourceAssertionStore
from sabueso.resolver.entity_resolver import UNIPROT_ACCESSION

RULE = "whole_molecule_lookup@1"


def _declarations(tile, codes):
    # Cite only assertions that actually state one of the matching ligand codes.
    ids = [
        key
        for rel in tile.relationships()
        if rel["predicate"] == "has_structure"
        and any(lig["comp_id"] in codes for lig in rel["qualifiers"].get("ligands", []))
        for key in rel["source_assertion_ids"]
    ]
    return _citations(
        SourceAssertionStore(tile.source_assertions),
        dict.fromkeys(ids),
        tile.pinned_ref(),
    )


def _named(msm, system, name, mode, inventory):
    key = name.casefold()
    tile = inventory()
    entities = [] if tile is None else tile.inventory["entities"]
    codes = set()
    declared = []
    for entity in entities:
        code = entity.get("component_id")
        if code and (
            (mode != "name" and code.casefold() == key)
            or (mode != "ccd" and (entity.get("description") or "").casefold() == key)
        ):
            codes.add(code)
            declared.append(
                {k: entity.get(k) for k in ("entity_id", "component_id", "locators")}
            )
    if tile is None and mode != "name" and name.isalnum():
        codes.add(name.upper())

    names = []
    if mode != "ccd":
        values = msm.get(system, element="molecule", molecule_name=True)
        names = [
            i
            for i, label in enumerate(values)
            if isinstance(label, str) and label.casefold() == key
        ]
    by_code = {}
    if codes:
        sizes = msm.get(system, element="molecule", n_groups=True)
        for code in sorted(codes):
            indices = native._selected(
                msm, system, f"group_name == {json.dumps(code)}", "molecule"
            )
            by_code[code] = [i for i in indices if sizes[i] == 1]

    indices = sorted(set(names).union(*by_code.values()))
    row = dict(
        basis=mode,
        molecule_indices=indices,
        name_indices=names,
        component_indices=by_code,
        declarations=declared,
        status="found" if indices else "absent",
    )
    if tile is not None:
        row["tile_ref"] = tile.pinned_ref()
        row["inventory_status"] = tile.inventory.get("status")
        if not indices:
            row["available_components"] = sorted(
                {
                    e["component_id"]
                    for e in entities
                    if e.get("component_id") and e["kind"] != "water"
                }
            )
            if row["inventory_status"] != "complete":
                row.update(status="unresolved", reason="incomplete_inventory")
    return row, _declarations(tile, codes) if declared else []


def _protein(card, system, structure_ref, rcsb_client):
    answer = card.find_in(
        system, structure_ref=structure_ref, rcsb_client=rcsb_client, output="both"
    )
    groups = answer.value if answer.status == "found" else []
    row = dict(
        basis="protein_card",
        status=answer.status,
        reason=answer.reason,
        card_ref=answer.subject_ref,
        match=answer.binding,
        molecule_indices=sorted({int(i) for group in groups for i in group}),
    )
    return row, answer.sources


def _lookup(msm, system, item, inventory, structure_ref, rcsb_client, resolver):
    if isinstance(item, Card):
        return _protein(item, system, structure_ref, rcsb_client)
    query = int(item) if isinstance(item, Integral) else item
    if isinstance(item, str):
        query = item.strip()
        key = query.casefold()
        prefix, _, value = query.partition(":")
        if key.startswith("uniprot:"):
            from sabueso import get_card

            if not UNIPROT_ACCESSION.fullmatch(value.upper()):
                raise ArgumentError("Invalid UniProt accession.", argument="selection")
            card = get_card("uniprot:" + value.upper(), resolver=resolver)
            return _protein(card, system, structure_ref, rcsb_client)
        if key.startswith(("pdb.ligand:", "name:")):
            mode = "name" if prefix.casefold() == "name" else "ccd"
            if not value.strip() or (
                mode == "ccd" and not re.fullmatch("[a-zA-Z0-9]+", value)
            ):
                raise ArgumentError(
                    "Invalid name or CCD component code.", argument="selection"
                )
            return _named(msm, system, value.strip(), mode, inventory)
        if key.startswith("msm:"):
            query = value.strip()
            if not query:
                raise ArgumentError("Empty MolSysMT expression.", argument="selection")
        elif msm.element.molecule.is_molecule_type(key):
            query = f"molecule_type == {json.dumps(key.removesuffix('s'))}"
        elif (
            query != "all"
            and query not in msm.configure.selection_shortcuts["MolSysMT"]
            and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ,()'-]*", query)
            and not re.search(
                r"\b(within|bonded to|in (?:atoms|groups|molecules) of)\b", query
            )
        ):
            return _named(msm, system, query, "name_or_code", inventory)
    if (
        isinstance(query, str)
        and " within " in query
        and msm.get(system, n_structures=True) != 1
    ):
        raise ArgumentError(
            "A spatial selection requires a single frame.", argument="selection"
        )
    indices = sorted(set(native._selected(msm, system, query, "molecule")))
    return dict(
        basis="molsysmt",
        molecule_indices=indices,
        status="found" if indices else "absent",
    ), []


def _summary(answer):
    rows = answer.binding["selectors"]
    return dict(
        rule=RULE,
        status=answer.status,
        reason=answer.reason,
        n_molecules=len(answer.value),
        molecule_indices=answer.value[:32],
        n_selectors=len(rows),
        sources=_sample(answer.sources, _citation),
        selectors=[
            {
                k: r[k]
                for k in ("basis", "status", "reason", "tile_ref", "card_ref")
                if k in r
            }
            for r in rows[:16]
        ],
    )


@recorded_operation("sabueso.find_molecules")
@signal(tags=["api"])
@arg_digest()
def find_molecules(
    molecular_system,
    selection,
    *,
    structure_ref=None,
    output="value",
    resolver=None,
    rcsb_client=None,
    skip_digestion=False,
    return_recorda=False,
):
    """Find whole molecules and return unique zero-based indices in source order.

    Supply a loaded MolSys and a molecule index, type, name, CCD code,
    MolSysMT expression, UniProt identifier or protein Card. A flat list or
    tuple requests their union. None requests nothing. Use name: for a
    literal name, pdb.ligand: for a single-group component or msm: to force
    a MolSysMT expression. A PDB structure_ref enables deposited names and
    codes. Only the protein Card route verifies deposited correspondence.

    With output="value", an unmatched explicit selector raises ArgumentError.
    Use output="both" to inspect the status and binding of each selector,
    including partial unions, or output="source" for supporting citations.
    Selection on local attributes alone has no source citations.
    Set return_recorda=True to also return the operation record.
    """
    from sabueso import get_tile

    output = digest_output(output)
    structure_ref = digest_structure_ref(structure_ref)
    selection = digest_selection(selection)

    @cache
    def inventory():
        if structure_ref is None:
            return None
        return get_tile(structure_ref, rcsb_client=rcsb_client)

    items = [] if selection is None else [selection]
    if isinstance(selection, (tuple, list)):
        # A vector of native indices is a single MolSysMT selection.
        if all(isinstance(i, Integral) for i in selection):
            items = [list(map(int, selection))]
        else:
            items = list(selection)
    rows = []
    sources = []
    indices = set()
    if items:
        msm = native.provider()
        from molsysmt.native import MolSys

        if not isinstance(molecular_system, MolSys):
            raise ArgumentError(
                "Expected a loaded native MolSys.", argument="molecular_system"
            )
    for pos, item in enumerate(items):
        row, support = _lookup(
            msm, molecular_system, item, inventory, structure_ref, rcsb_client, resolver
        )
        row["selector_index"] = pos
        row["source_indices"] = list(range(len(sources), len(sources) + len(support)))
        rows.append(row)
        sources.extend(support)
        indices.update(row["molecule_indices"])
    failed = next((r for r in rows if r["status"] != "found"), None)
    status = "found" if rows else "not_requested"
    if failed:
        status = "partial" if indices else failed["status"]
    answer = PropertyAnswer(
        value=sorted(indices),
        sources=sources,
        status=status,
        reason=failed.get("reason") if failed else None,
        selection_rule=RULE,
        binding={"structure_ref": structure_ref, "selectors": rows},
    )
    record_output("molecules", _summary, answer)
    if output == "both":
        return answer
    if output == "source":
        return sources
    if failed:
        item = items[failed["selector_index"]]
        label = item.id if isinstance(item, Card) else item
        reason = failed.get("reason") or failed["status"]
        options = ""
        if "available_components" in failed:
            options = f" Deposited components: {failed['available_components']}."
        raise ArgumentError(
            f"No molecules matched {label!r} ({reason}).{options}",
            argument="selection",
        )
    return answer.value
