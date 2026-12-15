"""Check copy identity against a deposited generator and native PISA contacts."""

from sabueso.mappings.pdbe_pisa import CONTACTS

from .errors import ConnectorError

SCOPE_RULE = "pisa_identity_dimer_binding@1"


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


def identity_pair_gap(report, declaration, assembly_id, chains):
    """Require two untransformed protein copies corroborated by contact atoms."""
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
    return None


def _dimer_gap(header, declaration, details):
    """Bound the observed PISA 2.0 case without extrapolating local numbering."""
    assembly = header["assembly"]
    assembly_id = header["assembly_id"]
    container = declaration.get("rcsb_assembly_container_identifiers") or {}
    deposited = declaration.get("pdbx_struct_assembly") or {}
    if header["pisa_version"] != "2.0" or assembly["id"] != "1":
        return "unverified_pisa_numbering"
    if (
        container.get("assembly_id") != assembly_id
        or deposited.get("id", assembly_id) != assembly_id
        or deposited.get("oligomeric_count") != 2
        or assembly.get("size") != "2"
        or assembly.get("macromolecular_size") != "2"
        or assembly["interface_count"] != 1
        or len(details) != 1
        or details[0]["record"]["interface_id"] != "1"
    ):
        return "single_dimer_interface_required"
    report = details[0]["record"]
    chains = tuple(m["chain_id"] for m in report["molecules"])
    gap = identity_pair_gap(report, declaration, assembly_id, chains)
    if gap:
        return gap
    # Limit this reading to explicit, unambiguous two-chain compositions.
    if any(len(chain) != 1 for chain in chains) or assembly.get("composition") not in (
        "".join(chains),
        "".join(reversed(chains)),
    ):
        return "pisa_composition_unverified"
    return None


def check_numbering(header, declaration, details):
    """Return the extra binding rule only for independently verified copies."""
    assembly_id = header["assembly_id"]
    native_id = header["assembly"]["id"]
    if assembly_id == native_id:
        return None
    gap = _dimer_gap(header, declaration, details)
    if gap:
        raise ConnectorError(
            "PDBePISA assembly identifiers differ and copy correspondence "
            f"is unverified ({gap}).",
            extra={
                "assembly_id": assembly_id,
                "reported_assembly_id": native_id,
                "rule": SCOPE_RULE,
                "reason": gap,
            },
        )
    return SCOPE_RULE
