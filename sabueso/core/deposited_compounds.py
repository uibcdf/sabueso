"""Match intact native nonpolymer copies to independently declared CCD components."""

from collections import Counter, defaultdict

from depdigest import dep_digest

from sabueso.tools.db._rcsb_entry import revision

from . import molecular_query_native as native
from .compound_recognition import NAMED_COMPOUND_TYPES, ligand_smiles, normalized_smiles
from .deposited_alternates import UNLABELLED
from .deposited_definition import match_definition, template_summary
from .direct_query_model import coordinate_accession
from .source_assertion_store import generate_source_assertion_id


def _by(container, category, key):
    groups = defaultdict(list)
    for row in native._rows(container, category):
        groups[str(row[key])].append(row)
    return groups


def _declarations(container):
    """Require a single nonpolymer record and component definition per identity."""
    entities = _by(container, "pdbx_entity_nonpoly", "entity_id")
    components = _by(container, "chem_comp", "id")
    declarations = {}
    for label, rows in _by(container, "struct_asym", "id").items():
        if len(rows) != 1:
            continue
        entity = str(rows[0]["entity_id"])
        if len(entities[entity]) != 1:
            continue
        code = entities[entity][0]["comp_id"]
        if len(components[code]) != 1:
            continue
        definition = components[code][0]
        if str(definition.get("type")).lower() == "non-polymer":
            declarations[label] = (entity, code, definition.get("formula"))
    return declarations


def _external_connections(container):
    """Keep inter-instance source links separate from the local bond inventory."""
    result = defaultdict(list)
    for row in native._rows(container, "struct_conn"):
        left, right = (row.get(f"ptnr{i}_label_asym_id") for i in (1, 2))
        if left != right:
            result[left].append(row)
            result[right].append(row)
    return result


def original_components(scope, system, container, checksum):
    """Read the source declarations when the getter itself loaded the model."""
    sites = native._rows(container, "atom_site")
    atoms = {str(r["id"]): r for r in sites}
    if len(atoms) != len(sites) or {
        str(s.get("pdbx_PDB_model_num")) for s in sites
    } != {"1"}:
        return {}
    return component_checks(
        scope,
        system,
        system,
        container,
        checksum,
        native._atom_scope(scope.msm, system),
        atoms,
        None,
    )


def _check_chemistry(msm, system, original, indices):
    """Compare local chemical fields, allowing global bond numbering to change."""

    def state(model):
        return msm.physchem.get_chemical_readiness(
            model, selection=indices, structure_indices=[0]
        )

    current = state(system)
    if (
        current["chemical_state_status"] != "resolved"
        or any(
            len(current["connectivity"][key])
            for key in ("crossing_bond_indices", "invalid_bond_indices")
        )
        or current["fields"]["bond_order"]["status"] != "present"
    ):
        return None, {"reason": "deposited_component_connectivity_unverified"}
    if original is system:
        return current, None
    deposited = state(original)
    changed = [
        key
        for key in ("atom_indices", "bonded_atom_pairs")
        if current[key].tolist() != deposited[key].tolist()
    ]
    if not changed:
        for name, field in current["fields"].items():
            other = deposited["fields"][name]
            if any(
                field[k].tolist() != other[k].tolist() for k in ("values", "origin")
            ):
                changed.append(name)
    if changed:
        return None, {
            "reason": "deposited_component_chemistry_mismatch",
            "fields": sorted(changed),
        }
    return current, None


def _missing_heavy_atoms(sites, atoms):
    heavy = {a["atom_id"] for a in atoms if a["type_symbol"] not in {"H", "D", "T"}}
    return sorted(heavy.difference(site["label_atom_id"] for site in sites))


def _template_problem(report, sites, atoms, bonds):
    """Check elements and every internal bond after verifying the heavy atoms."""
    elements = {a["atom_id"]: a["type_symbol"] for a in atoms}
    names = [s["label_atom_id"] for s in sites]
    if (
        not set(elements.values()).difference({"H", "D", "T"})
        or len(elements) != len(atoms)
        or len(set(names)) != len(names)
        or any(
            elements.get(name) != site["type_symbol"] or site["type_symbol"] != symbol
            for name, site, symbol in zip(
                names, sites, report["fields"]["atom_type"]["values"], strict=True
            )
        )
    ):
        return {"reason": "deposited_component_atom_mismatch"}
    mismatch = {"reason": "deposited_component_bond_mismatch"}
    expected = {}
    present = set(names)
    for row in bonds:
        pair = frozenset((row["atom_id_1"], row["atom_id_2"]))
        if len(pair) != 2 or not pair.issubset(elements):
            return mismatch
        if not pair.issubset(present):
            continue
        order = {"sing": 1, "doub": 2, "trip": 3}.get(str(row["value_order"]).lower())
        if order is None or pair in expected:
            return mismatch
        expected[pair] = order
    actual = report["bonded_atom_pairs"]
    if not expected or len(expected) != len(actual):
        return mismatch
    by_index = dict(zip(report["atom_indices"], names, strict=True))
    for (a, b), order in zip(
        actual, report["fields"]["bond_order"]["values"], strict=True
    ):
        if expected.pop(frozenset((by_index[a], by_index[b])), None) != order:
            return mismatch
    return mismatch if expected else None


@dep_digest("rdkit")
def _depiction(msm, original, selected):
    # This projection may add ordinary hydrogens. It cannot determine
    # unreported charges or replace a source stereo declaration.
    try:
        return normalized_smiles(ligand_smiles(original, msm, selected))
    except (ValueError, TypeError, RuntimeError, NotImplementedError):
        return None


def _inventory(tile):
    """Index only the original, reproducible entry and its ligand statements."""
    from sabueso.tools.tile import pdb_tile

    pin = tile.pinned_ref()
    if (
        tile.inventory["status"] != "complete"
        or pin != pdb_tile(tile.source_entry()).pinned_ref()
    ):
        return None
    support = defaultdict(dict)
    for link in tile.relationships():
        if link["predicate"] == "has_structure":
            for ligand in link["qualifiers"].get("ligands", ()):
                for copy in ligand.get("instances", ()):
                    key = ligand["comp_id"], copy["asym_id"]
                    support[key].update(dict.fromkeys(link["source_assertion_ids"]))
    instances = defaultdict(list)
    for entity in tile.inventory["entities"]:
        for instance in entity["instances"]:
            instances[instance["asym_id"]].append((entity, instance))
    return pin, support, instances


def component_checks(
    scope,
    system,
    original,
    container,
    digest,
    axis,
    by_id,
    tile,
    *,
    include_selected=True,
    partners=None,
):
    """Record accepted and rejected copies on a verified coordinate axis."""
    indices = (
        {i for i in scope.indices if scope.check_component(i)}
        if include_selected
        else set()
    )
    candidates = set(indices)
    if partners:
        candidates.update(
            i for i, kind in enumerate(scope.types) if partners.accepts(kind)
        )
    declarations = _declarations(container)
    history = native._rows(container, "pdbx_audit_revision_history")
    if not candidates or not declarations or not history:
        return {}
    latest = revision(max(history, key=lambda row: int(row["ordinal"])))
    if latest is None:
        return {}
    entry = f"pdb:{coordinate_accession(container)}"
    if tile is None:
        # A direct PDB read already has the original bytes and model. An
        # independent system always needs the matching entry and revision.
        if original is not system:
            return {}
        pin, support, instances = None, defaultdict(dict), None
    else:
        inventory = _inventory(tile)
        if inventory is None:
            return {}
        pin, support, instances = inventory
    templates = _by(container, "chem_comp_atom", "comp_id")
    bonds = _by(container, "chem_comp_bond", "comp_id")
    connections = _external_connections(container)
    summaries = {}
    members = Counter(site["label_asym_id"] for site in by_id.values())
    alternates = defaultdict(set)
    for site in by_id.values():
        if site["label_alt_id"] not in UNLABELLED:
            alternates[site["label_asym_id"]].add(site["label_alt_id"])
    positions = defaultdict(list)
    for position, index in enumerate(axis["molecule_index"]):
        if index in candidates:
            positions[index].append(position)
    result = {}
    for index, selected in positions.items():
        if any(axis["atom_id"][p] not in by_id for p in selected):
            continue
        sites = [by_id[axis["atom_id"][p]] for p in selected]
        label = sites[0]["label_asym_id"]
        if label not in declarations:
            continue
        entity_id, code, formula = declarations[label]
        if not (index in indices and scope.check_component(index, code)) and not (
            partners and partners.accepts(scope.types[index], code)
        ):
            continue
        author = sites[0]["auth_asym_id"]
        number = str(sites[0]["auth_seq_id"])
        if len({axis["group_index"][p] for p in selected}) != 1 or any(
            s["label_asym_id"] != label
            or str(s["label_entity_id"]) != entity_id
            or s["label_comp_id"] != code
            or s["auth_asym_id"] != author
            or str(s["auth_seq_id"]) != number
            for s in sites
        ):
            continue
        if instances is not None:
            if len(instances[label]) != 1:
                continue
            entity, instance = instances[label][0]
            if (
                entity["kind"] != "non-polymer"
                or entity["entity_id"] != entity_id
                or entity["component_id"] != code
                or instance["auth_asym_ids"] != [author]
            ):
                continue
        context = {
            "entry": entry,
            "entry_revision": latest,
            "file_sha256": digest,
            "component_id": code,
            "entity_id": entity_id,
            "label_asym_id": label,
            "auth_asym_id": author,
            "auth_seq_id": number,
            "tile_ref": pin,
            "tile_source_assertion_ids": list(support[code, label]),
        }
        if alternates[label]:
            result[index] = {
                **context,
                "reason": "deposited_component_alternate_locations",
                "alternate_ids": sorted(alternates[label]),
            }
            continue
        if len(sites) != members[label]:
            result[index] = {**context, "reason": "deposited_component_incomplete_copy"}
            continue
        unsafe = [
            row
            for row in connections[label]
            if row.get("conn_type_id") not in {"metalc", "hydrog", "saltbr"}
        ]
        if unsafe:
            result[index] = {
                **context,
                "reason": "deposited_component_external_connection",
                "connection_types": sorted(
                    {str(row.get("conn_type_id")) for row in unsafe}
                ),
                "external_connections": unsafe,
            }
            continue
        # A partial observation can have no bonds at all, as in 4HHB PO4.
        missing = _missing_heavy_atoms(sites, templates[code])
        if missing:
            result[index] = {
                **context,
                "reason": "deposited_component_missing_heavy_atoms",
                "atoms": missing,
            }
            continue
        report, problem = _check_chemistry(scope.msm, system, original, selected)
        problem = problem or _template_problem(
            report, sites, templates[code], bonds[code]
        )
        if problem:
            result[index] = {**context, **problem}
            continue
        depiction = _depiction(scope.msm, original, selected)
        if not depiction:
            result[index] = {
                **context,
                "reason": "deposited_component_projection_unavailable",
            }
            continue
        if code not in summaries:
            summaries[code] = template_summary(templates[code], bonds[code])
        result[index] = {
            **context,
            "molecule_type": scope.types[index],
            "formula": formula,
            "template": summaries[code],
            "external_connections": connections[label],
            "projection_incomplete": all(
                report["fields"][field]["status"] == "missing"
                for field in (
                    "formal_charge",
                    "atom_stereochemistry",
                    "bond_stereochemistry",
                )
            ),
            "template_smiles": depiction,
            "atom_ids": [str(s["id"]) for s in sites],
            "bond_count": len(report["bonded_atom_pairs"]),
        }
    return result


def match_component(card, record, declaration):
    """Return independent support for a copy, without modifying shared declarations."""
    code = declaration["component_id"]
    if (
        declaration.get("reason")
        or not record
        or not record.get("normalized_smiles")
        or (card.get("identifiers.inchikey") or {}).get("value")
        != card.id.split(":")[-1]
    ):
        return None
    parts = record.get("representations", [record])
    ccd = [part for part in parts if part.get("component_id") == code]
    if len(ccd) != 1:
        return None
    agrees = record["normalized_smiles"] == declaration["template_smiles"]
    support = None
    for ref in ccd[0]["identity_assertion_ids"]:
        statement = card.source_assertion_store.get(ref)
        value = statement["asserted_value"]
        component = value["chem_comp"]
        if (
            statement.get("id") != ref
            or ref
            != generate_source_assertion_id(
                "PDB CCD", code, "relationships.same_as", value
            )
            or (component.get("type") or "").lower() != "non-polymer"
            or not component.get("formula")
        ):
            return None
        if "ccd_definition" in value:
            proof = match_definition(value, declaration, agrees)
        elif (
            declaration.get("molecule_type") in NAMED_COMPOUND_TYPES
            or component["formula"].split() != (declaration["formula"] or "").split()
        ):
            return None
        elif agrees and not (
            declaration["projection_incomplete"]
            and declaration["template"]
            and (
                declaration["template"]["atom_stereo"]
                or declaration["template"]["bond_stereo"]
            )
        ):
            proof = {"rule": "deposited_component_correspondence@1"}
        else:
            return None
        if proof is None or (support is not None and support != proof):
            return None
        support = proof
    return {**declaration, **support} if support else None
