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
from sabueso.core.compound_recognition import (
    COMPOUND_TYPES,
    assess_copy,
    captured_representation,
    ccd_code,
    definition_codes,
    graph_matches,
    native_graph,
    pubchem_cid,
    pubchem_representation,
)
from sabueso.core.deposited_compounds import match_component
from sabueso.core.direct_query_chemistry import compound_reader
from sabueso.core.errors import ArgumentError, ConnectorError, RecordNotFoundError
from sabueso.core.molecular_properties import PropertyAnswer, _citations
from sabueso.core.recorda_provenance import (
    _citation,
    _fields,
    _sample,
    record_output,
    recorded_operation,
)
from sabueso.core.source_assertion_store import SourceAssertionStore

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


def _compound(card, graphs, deposited, *, cid=None):
    """Compare only whole native copies, retaining uncertainty on either side."""
    row = dict(
        basis="small_molecule_card",
        card_ref=card.pinned_ref(),
        status="unresolved",
        molecule_indices=[],
    )
    record = pubchem_representation(card) if cid else captured_representation(card)
    if not record or (cid and record["cid"] != cid):
        row["reason"] = "source_chemical_representation_not_verified"
        return row, []
    row["match"] = record
    support = dict.fromkeys(
        record["source_assertion_ids"] + record["identity_assertion_ids"]
    )
    sources = _citations(card.source_assertion_store, support, row["card_ref"])
    if record.get("reason"):
        row["reason"] = record["reason"]
        return row, sources
    codes = {
        part["component_id"]
        for part in record.get("representations", [record])
        if "component_id" in part
    }
    unresolved = {}
    component_gap = None
    evidence = {}
    row["chemical_checks"] = []
    requested_definitions = (
        set(definition_codes([card])) if codes and deposited else set()
    )
    for check in graphs(requested_definitions):
        i = check["molecule_index"]
        declaration = None
        if (
            check["chemical_check"] == "insufficient_chemical_state"
            and codes
            and deposited is not None
        ):
            tile, bindings, reason = deposited()
            row["coordinate_status"] = reason
            context = (bindings or {}).get(i)
            if context and context.get("component_id") in codes:
                declaration = context
        assessment = assess_copy(check, declaration=declaration)
        summary = {
            key: assessment[key]
            for key in (
                "molecule_index",
                "chemical_check",
                "recognition_basis",
                "recognition_rule",
            )
        }
        row["chemical_checks"].append(summary)
        gap = assessment.get("reason")
        if declaration:
            row["tile_ref"] = declaration["tile_ref"]
            evidence.update(dict.fromkeys(declaration["tile_source_assertion_ids"]))
        if "deposited_component" in assessment:
            match = match_component(card, record, declaration)
            if match:
                summary.update(matched=True, rule=match["rule"])
                row.setdefault("deposited_matches", []).append({**summary, **match})
                row["molecule_indices"].append(i)
                continue
            gap = "deposited_component_structure_unverified"
        if gap:
            summary.update(matched=None, reason=gap)
            unresolved[i] = dict(summary)
            if declaration and component_gap is None:
                component_gap = i
            if "component_rejection" in assessment:
                unresolved[i]["component_rejection"] = assessment["component_rejection"]
        else:
            matched = graph_matches(record, check["normalized_smiles"], cid=cid)
            summary.update(matched=matched, rule=record["rule"])
            if matched:
                row["molecule_indices"].append(i)
    if evidence:
        sources.extend(
            _citations(
                SourceAssertionStore(tile.source_assertions), evidence, row["tile_ref"]
            )
        )
    if unresolved:
        # Explain the requested CCD component first. Keep all gaps on the
        # native axis, including earlier copies that could not be compared.
        first = component_gap if component_gap is not None else next(iter(unresolved))
        row.update(
            status="partial" if row["molecule_indices"] else "unresolved",
            reason=unresolved[first]["reason"],
            reason_molecule_index=first,
            unresolved_indices=list(unresolved),
            gaps=list(unresolved.values()),
        )
    else:
        row["status"] = "found" if row["molecule_indices"] else "absent"
    return row, sources


def _lookup(
    msm, system, item, inventory, structure_ref, rcsb_client, resolver, compound
):
    if isinstance(item, Card):
        if item.meta["entity_type"] == "small_molecule":
            return compound(item)
        return _protein(item, system, structure_ref, rcsb_client)
    query = int(item) if isinstance(item, Integral) else item
    if isinstance(item, str):
        query = item.strip()
        key = query.casefold()
        prefix, _, value = query.partition(":")
        if key.startswith(("uniprot:", "uniprot_id:")):
            from sabueso import get_card

            accession = native.primary_accession(query)
            if not accession:
                raise ArgumentError("Invalid UniProt accession.", argument="selection")
            card = get_card("uniprot:" + accession, resolver=resolver)
            return _protein(card, system, structure_ref, rcsb_client)
        if key.startswith("pubchem:"):
            cid = pubchem_cid(query)
            if not cid:
                raise ArgumentError("Invalid PubChem CID.", argument="selection")
            return compound(cid=cid)
        if key.startswith(("pdb.ligand:", "name:")):
            mode = "name" if prefix.casefold() == "name" else "ccd"
            if not value.strip() or (mode == "ccd" and not ccd_code(query)):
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


def _gap_summary(gap):
    rejection = gap.get("component_rejection", {})
    summary = {
        **_fields(gap, "molecule_index", "reason", "recognition_basis"),
        **_fields(rejection, "component_id", "label_asym_id", "file_sha256", "fields"),
    }
    for key in ("alternate_ids", "atoms", "connection_types"):
        if key in rejection:
            summary[key] = _sample(rejection[key])
    if "external_connections" in rejection:
        summary["connection_ids"] = _sample(
            rejection["external_connections"], lambda connection: connection.get("id")
        )
    return summary


def _selector_summary(row):
    summary = {
        key: row[key]
        for key in (
            "basis",
            "status",
            "reason",
            "reason_molecule_index",
            "tile_ref",
            "card_ref",
            "coordinate_status",
        )
        if key in row
    }
    if "deposited_matches" in row:
        summary["deposited_matches"] = _sample(
            row["deposited_matches"],
            lambda match: {
                key: match[key]
                for key in (
                    "molecule_index",
                    "rule",
                    "file_sha256",
                    "component_id",
                    "label_asym_id",
                    "chemical_check",
                    "identity_scope",
                    "ccd_definition_sha256",
                    "projection_agrees",
                )
                if key in match
            },
        )
    if "chemical_checks" in row:
        summary["chemical_checks"] = _sample(row["chemical_checks"])
    if "gaps" in row:
        summary["gaps"] = _sample(row["gaps"], _gap_summary)
    return summary


def _summary(answer):
    rows = answer.binding["selectors"]
    return dict(
        rule=answer.selection_rule,
        status=answer.status,
        reason=answer.reason,
        n_molecules=len(answer.value),
        molecule_indices=answer.value[:32],
        n_selectors=len(rows),
        sources=_sample(answer.sources, _citation),
        selectors=[_selector_summary(row) for row in rows[:16]],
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
    pubchem_client=None,
    skip_digestion=False,
    return_recorda=False,
):
    """Find whole molecules and return unique zero-based indices in source order.

    Supply a loaded MolSys and a molecule index, type, name, CCD code,
    MolSysMT expression, UniProt or PubChem identifier, protein Card or
    small-molecule Card. A flat list or tuple requests their union.
    None requests nothing. Use name: for a
    literal name, pdb.ligand: for a single-group component or msm: to force
    a MolSysMT expression. A PDB structure_ref enables deposited names and
    codes. It also enables verification against the original PDB model.
    A compound Card uses a captured PubChem or CCD graph. An explicit
    pubchem:CID reads that record through pubchem_client. With an incomplete
    graph, a CCD Card can identify an intact deposited component by its
    verified source declaration. A matching label alone is insufficient.

    With output="value", an unmatched explicit selector raises ArgumentError.
    Use output="both" to inspect the status and binding of each selector,
    including partial unions, or output="source" for supporting citations.
    For a compound gap, reason_molecule_index identifies the copy behind
    the selector's reason. A gap in the requested CCD component takes
    priority over an unrelated incomplete graph.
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

    @cache
    def native_scope():
        cards = (item for item in items if isinstance(item, Card))
        return native.NativeScope(
            molecular_system,
            "all",
            capture_groups=False,
            definitions=definition_codes(cards) if structure_ref else (),
        )

    @cache
    def deposited():
        from sabueso.core.card_find_in import _prove_reference
        from sabueso.tools.db import rcsb

        try:
            tile = inventory()
        except (ConnectorError, RecordNotFoundError, OSError):
            return None, None, "reference_unavailable"
        return _prove_reference(
            native_scope(),
            molecular_system,
            structure_ref,
            rcsb_client if rcsb_client is not None else rcsb.OnlineRCSBClient(),
            tile=tile,
            include_components=True,
        )

    @cache
    def graph(i):
        check = native_graph(native_scope().msm, molecular_system, i)
        # Reuse each graph across selectors without retaining atom and bond tables.
        check["chemistry"] = _fields(
            check["chemistry"], "crossing_bonds", "invalid_bonds"
        )
        return check

    def graphs(requested_definitions):
        scope = native_scope()
        for i in scope.indices:
            if scope.types[i] in COMPOUND_TYPES:
                yield graph(i)
            elif requested_definitions and scope.check_component(i):
                _, bindings, reason = deposited()
                context = (bindings or {}).get(i)
                if reason or (
                    context and context.get("component_id") in requested_definitions
                ):
                    yield graph(i)

    read_compound = compound_reader(pubchem_client)

    def compound(card=None, *, cid=None):
        if cid:
            card, _ = read_compound(None, cid)
            if isinstance(card, PropertyAnswer):
                return dict(
                    basis="small_molecule_card",
                    cid=cid,
                    molecule_indices=[],
                    status=card.status,
                    reason=card.reason,
                ), []
        return _compound(card, graphs, deposited if structure_ref else None, cid=cid)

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
            msm,
            molecular_system,
            item,
            inventory,
            structure_ref,
            rcsb_client,
            resolver,
            compound,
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
        selection_rule="whole_molecule_lookup@3"
        if any("coordinate_status" in r for r in rows)
        else "whole_molecule_lookup@2"
        if any(r["basis"] == "small_molecule_card" for r in rows)
        else RULE,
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
        message = (
            "Incomplete selection for"
            if failed["molecule_indices"]
            else "No molecules matched"
        )
        raise ArgumentError(
            f"{message} {label!r} ({reason}).{options}",
            argument="selection",
        )
    return answer.value
