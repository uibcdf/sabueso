"""Join named component declarations without reconstructing a chemical state."""

from .snapshot import canonical_json, digest


def template_summary(atoms, bonds):
    """Compare all named rows, including hydrogens absent from the model."""
    names, pairs = {}, {}
    aromatic_atoms, aromatic_bonds = [], []
    for row in atoms:
        name = row["atom_id"]
        stereo = row.get("pdbx_stereo_config")
        flag = row.get("pdbx_aromatic_flag")
        if name in names or stereo not in ("R", "S", "N") or flag not in ("Y", "N"):
            return None
        names[name] = (row["type_symbol"], stereo)
        if flag == "Y":
            aromatic_atoms.append(name)
    for row in bonds:
        pair = tuple(sorted((row["atom_id_1"], row["atom_id_2"])))
        stereo = row.get("pdbx_stereo_config")
        flag = row.get("pdbx_aromatic_flag")
        if (
            pair in pairs
            or pair[0] == pair[1]
            or not all(name in names for name in pair)
            or stereo not in ("E", "Z", "N")
            or flag not in ("Y", "N")
        ):
            return None
        pairs[pair] = (str(row["value_order"]).upper(), stereo)
        if flag == "Y":
            aromatic_bonds.append(list(pair))
    if not names or not pairs:
        return None
    return {
        "named_atoms_and_bonds": digest(canonical_json([names, sorted(pairs.items())])),
        "atom_stereo": {k: v for k, (_, v) in names.items() if v != "N"},
        "bond_stereo": [[*k, v] for k, (_, v) in pairs.items() if v != "N"],
        "aromatic_atoms": sorted(aromatic_atoms),
        "aromatic_bonds": sorted(aromatic_bonds),
    }


def _same_record(claim, definition):
    """Require the CCD file itself to state the Card's exact descriptors."""
    record = claim["chem_comp"]
    source = definition["chem_comp"]
    if (
        source["id"] != record["id"]
        or source["formula"].split() != record["formula"].split()
        or source["type"].lower() != "non-polymer"
        or source["pdbx_release_status"] != "REL"
        or record.get("pdbx_release_status") != "REL"
        or (
            record.get("pdbx_formal_charge") is not None
            and str(record["pdbx_formal_charge"]) != source["pdbx_formal_charge"]
        )
        or (
            not record.get("pdbx_modified_date")
            or record["pdbx_modified_date"][:10] != source["pdbx_modified_date"]
        )
    ):
        return False
    for field, kind, program in (
        ("InChI", "InChI", "InChI"),
        ("InChIKey", "InChIKey", "InChI"),
        ("SMILES_stereo", "SMILES_CANONICAL", "OpenEye OEToolkits"),
    ):
        values = [
            row["descriptor"]
            for row in definition["pdbx_chem_comp_descriptor"]
            if row["type"] == kind and row["program"] == program
        ]
        if values != [claim["descriptors"][field]]:
            return False
    return True


def _formula_check(record, declaration, atoms):
    """Accept a separate signed token only with independent, agreeing charge data."""
    formula = record["formula"].split()
    deposited = (declaration.get("formula") or "").split()
    if formula and deposited == formula:
        return {}
    charge = record.get("pdbx_formal_charge")
    if (
        declaration.get("molecule_type") != "ion"
        or not formula
        or type(charge) is not int
        or not charge
        or deposited != [*formula, f"{charge:+d}"]
        or sum(int(a["charge"]) for a in atoms) != charge
    ):
        return None
    return {
        "rule": "deposited_component_charged_definition@1",
        "entry_charge_token": deposited[-1],
        "ccd_formula": record["formula"],
    }


def match_definition(claim, declaration, same_depiction):
    """Retain representational differences but require the same named template."""
    definition = claim["ccd_definition"]
    entry = declaration["template"]
    if not entry or (not same_depiction and not declaration["projection_incomplete"]):
        return None
    try:
        if not _same_record(claim, definition):
            return None
        atoms = definition["chem_comp_atom"]
        formula = _formula_check(claim["chem_comp"], declaration, atoms)
        if formula is None:
            return None
        ccd = template_summary(atoms, definition["chem_comp_bond"])
        if not ccd or ccd["named_atoms_and_bonds"] != entry["named_atoms_and_bonds"]:
            return None
        return {
            "rule": "deposited_component_definition@1",
            **formula,
            "identity_scope": "deposited_component",
            "ccd_definition_sha256": definition["sha256"],
            "projection_agrees": same_depiction,
            "unknown_ccd_charges": [
                a["atom_id"] for a in atoms if a["charge"] in ("?", ".")
            ],
            "aromaticity_differences": {
                key: {
                    "entry_only": [v for v in entry[key] if v not in ccd[key]],
                    "ccd_only": [v for v in ccd[key] if v not in entry[key]],
                }
                for key in ("aromatic_atoms", "aromatic_bonds")
                if entry[key] != ccd[key]
            },
        }
    except (KeyError, TypeError, AttributeError, ValueError):
        return None
