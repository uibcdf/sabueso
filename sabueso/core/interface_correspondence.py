"""Local candidate relationships between two independently numbered reports."""

from copy import deepcopy

from sabueso.mappings import eppic
from sabueso.mappings.pdbe_pisa import CONTACTS

from .errors import ArgumentError
from .quantities import to_quantity
from .tile import PISA_INTERFACE_FORMAT

RULE = "pisa_eppic_asymmetric_unit_candidates@1"


def _consistent_transform(operator):
    """Some assembly captures also include a numerical rotation and translation."""
    expected = {f"matrix_{i}_{j}": int(i == j) for i in (1, 2, 3) for j in (1, 2, 3)}
    expected.update({f"vector_{i}": 0 for i in (1, 2, 3)})
    if not expected.keys() & operator.keys():
        return True
    return all(
        type(operator.get(key)) in (int, float) and operator[key] == value
        for key, value in expected.items()
    )


def _identity_assembly(declaration, assembly_id, chains):
    """Only a single explicit asymmetric-unit copy of both labels is supported."""
    generators = declaration.get("pdbx_struct_assembly_gen")
    operators = declaration.get("pdbx_struct_oper_list")
    if not (
        isinstance(generators, list)
        and len(generators) == 1
        and isinstance(generators[0], dict)
        and isinstance(operators, list)
        and len(operators) == 1
        and isinstance(operators[0], dict)
    ):
        return False
    generator, operator = generators[0], operators[0]
    labels = generator.get("asym_id_list")
    return (
        generator.get("assembly_id") == assembly_id
        and isinstance(labels, list)
        and all(labels.count(chain) == 1 for chain in chains)
        and isinstance(operator.get("id"), str)
        and operator["id"].isdecimal()
        and generator.get("oper_expression") == operator["id"]
        and operator.get("type") == "identity operation"
        and operator.get("symmetry_operation") == "x,y,z"
        and _consistent_transform(operator)
    )


def _consistent_contacts(report, chains):
    """Require actual contacts with matching author, label and original labels."""
    observed = False
    for kind in CONTACTS:
        count = report["number_" + kind]
        if not count:
            continue
        observed = True
        contacts = report[kind]
        sides = []
        for side in (1, 2):
            prefix = f"atom_site_{side}_"
            names = contacts.get(prefix + "chains")
            if (
                not names
                or names != contacts.get(prefix + "label_asym_ids")
                or names != contacts.get(prefix + "orig_label_asym_ids")
            ):
                return False
            sides.append(names)
        if any(
            (first, second) not in (chains, chains[::-1])
            for first, second in zip(*sides, strict=True)
        ):
            return False
    return observed


def _scope_gap(report, declaration, assembly_id, chains, entry):
    if (
        chains[0] == chains[1]
        or any(chain in (".", "?") or not chain.strip() for chain in chains)
        or any(m.get("molecule_class") != "Protein" for m in report["molecules"])
    ):
        return "distinct_protein_chains_required"
    if not _identity_assembly(declaration, assembly_id, chains):
        return "assembly_identity_operation_unverified"
    if not _consistent_contacts(report, chains):
        return "pisa_chain_labels_unverified"
    if entry.get("ncsOpsPresent") is not False:
        return "eppic_ncs_context_unverified"
    return None


def _exclusion(row, chains):
    if (row["chain1"], row["chain2"]) not in (chains, chains[::-1]):
        return "different_chain_pair"
    if row.get("prot1") is not True or row.get("prot2") is not True:
        return "eppic_protein_pair_unverified"
    if (
        row["operatorType"] != "AU"
        or row["operator"] != "X,Y,Z"
        or any(
            type(row.get(key)) is not int or row[key] != 0
            for key in ("operatorId", "xtalTrans_x", "xtalTrans_y", "xtalTrans_z")
        )
    ):
        return "eppic_identity_operation_unverified"
    return None


def eppic_candidates(tile, annotations):
    """Compare explicit chain and operator context without assigning equivalence."""
    capture = tile.to_dict()
    if capture["format"] != PISA_INTERFACE_FORMAT:
        raise ArgumentError("Expected a captured PDBePISA interface Tile.")
    context = capture["fields"]["interface_context"]
    pisa = context["value"]
    report = capture["fields"]["report"]["value"]
    declaration = capture["source_assertions"][0]["asserted_value"]
    chains = tuple(m["chain_id"] for m in report["molecules"])
    # The source mappers recheck the bundle, its hashes and cluster references.
    interfaces = eppic.map_interfaces(annotations)
    assemblies = eppic.map_assemblies(annotations)
    entry = annotations["record"]["entry"]
    if entry["pdbCode"] != pisa["pdb_id"].lower():
        raise ArgumentError(
            "The EPPIC bundle belongs to a different PDB entry.",
            argument="eppic_annotations",
        )
    gap = _scope_gap(report, declaration, pisa["assembly_id"], chains, entry)
    result = {
        "rule": RULE,
        "status": "unavailable",
        "reason": gap,
        "revision_agreement": "unverified",
        "residue_correspondence": "not_assessed",
        "pisa": {
            **pisa,
            "tile_ref": capture["pin"],
            "source_assertion_ids": context["source_assertion_ids"],
            "chains": list(chains),
            "area": tile.get(interface_area=True),
        },
        "eppic": {
            "pdb_id": entry["pdbCode"].upper(),
            "release_date": deepcopy(entry.get("releaseDate")),
            "run_parameters": deepcopy(entry["runParameters"]),
            "exhaustive_assembly_enumeration": entry["exhaustiveAssemblyEnumeration"],
            "component_metadata": deepcopy(annotations["component_metadata"]),
            "interface_count": len(interfaces),
        },
        "candidates": [],
        "excluded": [],
    }
    if gap:
        return result
    for assertion in interfaces:
        value = assertion["asserted_value"]
        row = assertion["source_metadata"]["native_annotation"]
        item = {
            "interface_id": value["interfaceId"],
            "cluster_id": value["clusterId"],
            "source_assertion_id": assertion["id"],
            "chains": [value["chain1"], value["chain2"]],
            "operator": value["operator"],
            "operator_type": value["operatorType"],
        }
        reason = _exclusion(row, chains)
        if reason:
            result["excluded"].append({**item, "reason": reason})
            continue
        # A cluster can occur in several assemblies. The unit cell is separate.
        memberships = []
        for assembly in assemblies:
            data = assembly["asserted_value"]
            if (
                data["unitCellAssembly"]
                or value["clusterId"] not in data["interface_cluster_ids"]
            ):
                continue
            memberships.append(
                {
                    "assembly_id": data["id"],
                    "source_assertion_id": assembly["id"],
                    "topologically_valid": data["topologicallyValid"],
                    "scores": data["assemblyScores"],
                }
            )
        result["candidates"].append(
            {
                **item,
                "pisa_sides": [chains.index(chain) for chain in item["chains"]],
                "area": to_quantity(value["area"]),
                "scores": value["interfaceScores"],
                "cluster_assemblies": memberships,
            }
        )
    count = len(result["candidates"])
    result["status"] = (
        "ambiguous" if count > 1 else "candidate" if count else "no_candidate"
    )
    return result
