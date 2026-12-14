"""Source-scoped projections for the molecular property census."""

from dataclasses import replace

from . import ligand_site_scope as source_scope
from .oligomer import declaration_scope

STATE_PATH = "annotations.subunit"
STATE_RULE = "literal_oligomeric_state@1"
COUNTS = {
    "monomer": 1,
    "dimer": 2,
    "trimer": 3,
    "tetramer": 4,
    "pentamer": 5,
    "hexamer": 6,
    "heptamer": 7,
    "octamer": 8,
    "nonamer": 9,
    "decamer": 10,
    "dodecamer": 12,
}


def _state(text):
    token = " ".join(text.casefold().split()).removesuffix(".")
    prefix = next((kind for kind in ("homo", "hetero") if token.startswith(kind)), "")
    stem = token.removeprefix(prefix)
    count = COUNTS.get(stem)
    composition = None
    if prefix and count and count > 1:
        composition = f"{prefix}meric"
    elif token == "monomer":
        composition = "single_subunit"
    else:
        count = COUNTS.get(token)
    return {
        "state": token if count else None,
        "subunit_count": count,
        "composition": composition,
        "reported_text": text,
    }


def oligomeric_state(card, pin, *, cite):
    from .molecular_properties import PropertyAnswer, _add_support, _annotation_answer

    node = card.get(STATE_PATH) or {}
    values = node.get("value")
    if values is not None and not isinstance(values, list):
        return PropertyAnswer(status="unavailable", reason="unsupported_source_value")
    subject = card.id.removeprefix("sabueso:protein:")
    items, support = [], {}
    for text in values or []:
        if not isinstance(text, str) or not text.strip():
            continue
        sources, problems = source_scope.matching(card, node, STATE_PATH, text, subject)
        if sources and not problems:
            _add_support(support, [row["id"] for row in sources], len(items))
            items.append(_state(text))
    answer = _annotation_answer(card, pin, items, support, (STATE_PATH,), cite=cite)
    if values and len(items) != len(values):
        answer = replace(
            answer,
            status="partial" if items else "unavailable",
            reason="support_not_recorded",
        )
    elif items and any(item["state"] is None for item in items):
        answer = replace(answer, status="partial", reason="unparsed_subunit_statement")
    return replace(answer, selection_rule=STATE_RULE)


def _relationship_report(card, pin, predicate, project, *, cite):
    from .molecular_properties import PropertyAnswer, _add_support, _citations

    subject = card.id.removeprefix("sabueso:protein:")
    scopes, support, items = [], {}, []
    for row in card.relationships(predicate):
        scope = declaration_scope(card, row, subject)
        if scope["status"] != "comparable":
            scopes.append(
                {
                    "subject": row.get("object_ref"),
                    "status": "unavailable",
                    "reason": scope["reason"],
                }
            )
            continue
        values = project(row)
        refs = scope["source_assertion_ids"]
        if predicate == "has_structure" and values is not None:
            declared = row["qualifiers"]["assemblies"]
            refs = [
                ref
                for ref in refs
                if (
                    card.source_assertion_store.get(ref)["source"]["name"] == "RCSB PDB"
                    and source_scope.equal(
                        card.source_assertion_store.get(ref)["asserted_value"].get(
                            "assemblies"
                        ),
                        declared,
                    )
                )
            ]
            if not refs:
                scopes.append(
                    {
                        "subject": row["object_ref"],
                        "status": "unavailable",
                        "reason": "assembly_support_not_recorded",
                    }
                )
                continue
        scopes.append(
            {
                "subject": row["object_ref"],
                "status": "conflicting"
                if predicate == "has_structure"
                and (row.get("qualifier_conflicts") or {}).get("assemblies")
                else "known"
                if values is not None
                else "not_queried",
            }
        )
        for value in values or []:
            _add_support(support, refs, len(items))
            items.append(value)
    status = "known" if items else "not_queried"
    if any(scope["status"] == "conflicting" for scope in scopes):
        status = "conflicting"
    elif any(scope["status"] == "unavailable" for scope in scopes):
        status = "partial" if items else "unavailable"
    elif items and any(scope["status"] != "known" for scope in scopes):
        status = "partial"
    elif not items and scopes and all(scope["status"] == "known" for scope in scopes):
        status = "not_stated"
    return PropertyAnswer(
        items if items or status == "not_stated" else None,
        _citations(card.source_assertion_store, support, pin) if cite else [],
        status,
        coverage=scopes,
    )


def _assemblies(row):
    values = row["qualifiers"].get("assemblies")
    if not isinstance(values, list) or any(
        not isinstance(value, dict) for value in values
    ):
        return None
    return [
        {
            **assembly,
            "structure_ref": row["object_ref"],
            "qualifier_conflicts": row.get("qualifier_conflicts"),
        }
        for assembly in values
    ]


def biological_assemblies(subject, pin, *, cite):
    from .molecular_properties import _reported_list, _tile_field
    from .tile import Tile

    if not isinstance(subject, Tile):
        return _relationship_report(
            subject, pin, "has_structure", _assemblies, cite=cite
        )
    from sabueso.mappings.rcsb_structures import _assemblies as project

    return _tile_field(
        subject,
        pin,
        cite=cite,
        field_name="assemblies",
        project=lambda rows: [
            {**row, "structure_ref": subject.subject_ref}
            for row in project({"assemblies": _reported_list(rows)})
        ],
    )


def _interface(row):
    return [{"partner_ref": row["object_ref"], **row["qualifiers"]}]


def interfaces(card, pin, *, cite, structure_ref=None):
    from .molecular_properties import _coverage, _missing
    from .tile import Tile

    if isinstance(card, Tile):
        from .pisa_tile import pisa_interfaces

        return pisa_interfaces(card, pin, cite=cite)

    def project(row):
        if structure_ref is None:
            return _interface(row)
        (value,) = _interface(row)
        residues = [
            {**residue, "observed_in": observed}
            for residue in value["residues"]
            if (
                observed := [
                    site
                    for site in residue["observed_in"]
                    if site["structure"] == structure_ref
                ]
            )
        ]
        return (
            [{**value, "residues": residues, "structures": [structure_ref]}]
            if residues
            else []
        )

    answer = _relationship_report(card, pin, "has_interface_with", project, cite=cite)
    if answer.status == "not_queried" and not answer.coverage:
        paths = ("relationships.has_interface_with",)
        return _missing(_coverage(card, paths), paths, collection=True)
    return answer


def deposited_assemblies(tile, label):
    """Project only declared assembly memberships of the original label asym ID."""
    answer = biological_assemblies(tile, tile.pinned_ref(), cite=True)
    if answer.status != "known":
        return answer
    items = []
    incomplete = False
    for assembly in answer.value:
        generation = assembly.get("generation") or {}
        generators = generation.get("pdbx_struct_assembly_gen")
        if (
            not isinstance(generators, list)
            or not generators
            or any(
                not isinstance(row, dict)
                or not isinstance(row.get("asym_id_list"), list)
                for row in generators
            )
        ):
            incomplete = True
            continue
        if any(label in row["asym_id_list"] for row in generators):
            items.append(assembly)
    return replace(
        answer,
        value=(items or None) if incomplete else items,
        status="partial" if incomplete else "known" if items else "not_stated",
        reason="assembly_membership_unavailable" if incomplete else None,
    )


def interface_property(tile, pin, *, cite, name):
    from .pisa_interface import read

    return read(tile, pin, cite=cite, name=name)


def pisa_summary(tile, pin, *, cite):
    from .pisa_tile import pisa_summary as read

    return read(tile, pin, cite=cite)
