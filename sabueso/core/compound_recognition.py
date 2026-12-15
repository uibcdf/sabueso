"""Source-bound recognition shared by direct, captured and inventory reads."""

import re

from depdigest import dep_digest

CHEMICAL_RULE = "pubchem_isomeric_graph_ordinary_hydrogen@1"


@dep_digest("rdkit")
def normalized_smiles(text):
    """Use MolSysMT's isomeric round trip to compare source representations."""
    from smonitor.integrations import FormatError

    from .molecular_query_native import provider

    if not isinstance(text, str) or not text.strip():
        return None
    msm = provider()

    def canonical(value):
        molecule = msm.convert("smiles:" + value, to_form="rdkit.Mol")
        return msm.convert(molecule, to_form="string:smiles").removeprefix("smiles:")

    try:
        encoded = canonical(text)
        # Atom maps label a particular record. Remove labels only on the
        # serialized molecule, then let the provider choose the traversal again.
        unlabelled = re.sub(r":[0-9]+(?=\])", "", encoded)
        return (canonical(unlabelled) if unlabelled != encoded else encoded) or None
    except FormatError:
        return None


def native_smiles(scope, system, index):
    msm = scope.msm
    (atoms,) = msm.get(system, element="molecule", selection=[index], atom_index=True)
    return chemical_input(msm, system, atoms)


def chemical_input(msm, system, atoms):
    """Report both the graph and the limits of the selected atom set."""
    if not atoms:
        return None, {}, "missing_atom_membership"
    structures = [0] if msm.get(system, n_structures=True) else "all"
    chemistry, incomplete = ligand_chemistry(
        system, msm, atoms, structure_indices=structures
    )
    if (
        incomplete
        or set(chemistry["bond_order_origins"]) - {"explicit"}
        or chemistry["field_status"]["formal_charge"] != "present"
    ):
        return None, chemistry, "insufficient_chemical_state"
    try:
        smiles = ligand_smiles(system, msm, atoms)
    except (ValueError, TypeError, RuntimeError, NotImplementedError) as exc:
        return (
            None,
            chemistry,
            f"chemical_representation_unavailable:{type(exc).__name__}",
        )
    return smiles, chemistry, None


def ligand_smiles(system, msm, atoms):
    ligand = msm.convert(system, selection=atoms, to_form="rdkit.Mol")
    return msm.convert(ligand, to_form="string:smiles").removeprefix("smiles:")


def broken_connectivity(chemistry):
    return bool(chemistry.get("crossing_bonds") or chemistry.get("invalid_bonds"))


def ligand_chemistry(molsys, msm, selection, *, structure_indices="all"):
    report = msm.physchem.get_chemical_readiness(
        molsys, selection=selection, structure_indices=structure_indices
    )
    orders = report["fields"]["bond_order"]
    multiplicity = report["fields"]["covalent_multiplicity"]
    chemistry = {
        "state": report["chemical_state_status"],
        "chemical_state_index": report["chemical_state_index"],
        "atom_indices": report["atom_indices"].tolist(),
        "bond_indices": report["bond_indices"].tolist(),
        "bonded_atom_pairs": report["bonded_atom_pairs"].tolist(),
        "bond_orders": orders["values"].tolist(),
        "bond_order_origins": orders["origin"].tolist(),
        "covalent_multiplicity": multiplicity["values"].tolist(),
        "crossing_bonds": report["connectivity"]["crossing_bond_indices"].tolist(),
        "invalid_bonds": report["connectivity"]["invalid_bond_indices"].tolist(),
        "bond_order_status": orders["status"],
        "field_status": {
            name: field["status"] for name, field in report["fields"].items()
        },
    }
    incomplete = (
        chemistry["state"] != "resolved"
        or broken_connectivity(chemistry)
        or (
            orders["status"] not in {"present", "empty"}
            and multiplicity["status"] != "present"
        )
    )
    return chemistry, incomplete


def pubchem_cid(identifier):
    """Accept only a namespaced positive CID."""
    prefix, _, cid = (identifier or "").strip().partition(":")
    if (
        prefix.lower() == "pubchem"
        and cid.isascii()
        and cid.isdecimal()
        and cid.strip("0")
    ):
        return cid
    return None


def ccd_code(identifier):
    prefix, _, code = (identifier or "").strip().partition(":")
    if prefix.lower() == "pdb.ligand" and code.isascii() and code.isalnum():
        return code.upper()
    return None


def identity_support(identifier, card):
    """Require the provider's own link from the assigned code to this Card."""
    namespace, _, code = identifier.strip().partition(":")
    namespace = namespace.lower()
    provider = {"pdb.ligand": "PDB CCD", "pubchem": "PubChem"}.get(namespace)
    if (
        not provider
        or not (pubchem_cid(identifier) or ccd_code(identifier))
        or not (card.id or "").startswith("sabueso:small_molecule:inchikey:")
    ):
        return ()
    anchor = card.id.split(":", 2)[2]
    code = code.upper()
    subject = f"{namespace}:{code}"
    support = {}
    for link in card.relationships("same_as", object_ref=anchor):
        if link["subject_ref"] != subject:
            continue
        for ref in link.get("source_assertion_ids", ()):
            statement = card.source_assertion_store.get(ref) or {}
            source = statement.get("source") or {}
            claimed = statement.get("asserted_value")
            if (
                statement.get("field_path") == "relationships.same_as"
                and statement.get("subject_ref") == subject
                and source.get("name") == provider
                and source.get("record_id") == code
                and isinstance(claimed, dict)
                and claimed.get("object_ref") == anchor
            ):
                support[ref] = None
    return tuple(support)


def _pubchem_field(card, field, cid):
    """Only the statements of this CID may support the chemical comparison."""
    path = f"identifiers.{field}"
    node = card.get(path) or {}
    value = node.get("value")
    if (
        not isinstance(value, str)
        or not value
        or any(
            row.get("field", "").removesuffix(".value") == path
            for row in card.quality.get("conflicts", ())
        )
    ):
        return None, []
    support = []
    for ref in node.get("source_assertion_ids", ()):
        statement = card.source_assertion_store.get(ref) or {}
        source = statement.get("source") or {}
        if (
            statement.get("field_path") == path
            and statement.get("subject_ref") == f"pubchem:{cid}"
            and source.get("name") == "PubChem"
            and source.get("record_id") == cid
            and statement.get("asserted_value") == value
            and (
                field != "smiles"
                or (statement.get("source_metadata") or {}).get("representation")
                == "isomeric"
            )
        ):
            support.append(ref)
    return (value, support) if support else (None, [])


def pubchem_representation(card):
    """Return a verified source graph and the original assertions, or no match."""
    cid = (card.get("identifiers.pubchem") or {}).get("value")
    if not isinstance(cid, str) or not pubchem_cid(f"pubchem:{cid}"):
        return None
    links = identity_support(f"pubchem:{cid}", card)
    _, identifiers = _pubchem_field(card, "pubchem", cid)
    smiles, assertions = _pubchem_field(card, "smiles", cid)
    if not links or not identifiers or not smiles:
        return None
    normalized = normalized_smiles(smiles)
    if not normalized:
        return None
    return {
        "rule": CHEMICAL_RULE,
        "cid": cid,
        "normalized_smiles": normalized,
        "source_smiles": smiles,
        "source_assertion_ids": assertions,
        "identity_assertion_ids": [*links, *identifiers],
    }


def ccd_representation(card, code):
    """Use the stereo descriptor on the same CCD assertion as the identity link."""
    support = identity_support(f"pdb.ligand:{code}", card)
    texts = set()
    for ref in support:
        claim = card.source_assertion_store.get(ref)["asserted_value"]
        descriptor = claim.get("descriptors") or {}
        text = descriptor.get("SMILES_stereo")
        if not text or (claim.get("chem_comp") or {}).get("id") != code:
            return None
        texts.add(text)
    if len(texts) != 1:
        return None
    text = texts.pop()
    normalized = normalized_smiles(text)
    if not normalized:
        return None
    return {
        "rule": "ccd_stereo_graph_ordinary_hydrogen@1",
        "component_id": code,
        "normalized_smiles": normalized,
        "source_smiles": text,
        "source_assertion_ids": list(support),
        "identity_assertion_ids": list(support),
    }


def graph_matches(record, normalized, *, cid=None):
    return bool(
        record
        and normalized
        and (cid is None or record.get("cid") == cid)
        and record["normalized_smiles"] == normalized
    )


class CapturedCompounds:
    """Index only supported PubChem representations within this capture."""

    def __init__(self, subjects):
        self.compounds = [
            s
            for s in subjects
            if s.kind == "small_molecule" and s.value.get("identifiers.pubchem")
        ]
        self._representations = {}
        self._by_graph = None

    def _record(self, subject, code=None):
        key = subject.ref, code
        if key not in self._representations:
            self._representations[key] = (
                ccd_representation(subject.value, code)
                if code
                else pubchem_representation(subject.value)
            )
        return self._representations[key]

    def _matching(self, normalized):
        if self._by_graph is None:
            self._by_graph = {}
            for subject in self.compounds:
                record = self._record(subject)
                if record:
                    self._by_graph.setdefault(record["normalized_smiles"], []).append(
                        subject
                    )
        return self._by_graph.get(normalized, [])

    def resolve(self, scope, system, index, candidates, *, assignment, retained):
        """Verify each copy against the selected source. Never replace an assignment."""
        identifier = (assignment or {}).get("identifier")
        code = ccd_code(identifier)
        cid = pubchem_cid(identifier)
        constrained = assignment is not None or retained
        if constrained:
            if not candidates or not all(
                s.kind == "small_molecule" for s in candidates
            ):
                return candidates, {}
            if not (code or cid) and not any(
                s.value.get("identifiers.pubchem") for s in candidates
            ):
                return candidates, {}
        elif not self.compounds:
            return [], {}
        text, chemistry, gap = native_smiles(scope, system, index)
        details = {"chemistry": chemistry, "input_smiles": text}
        if gap:
            if assignment and not broken_connectivity(chemistry):
                return candidates, {**details, "chemical_check": gap}
            return [], {**details, "reason": gap}
        normalized = normalized_smiles(text)
        details.update(normalized_smiles=normalized)
        if not normalized:
            return [], {**details, "reason": "invalid_smiles"}
        if constrained:
            if len({s.ref for s in candidates}) > 1:
                return candidates, details
            matches = [
                s
                for s in candidates
                if graph_matches(self._record(s, code), normalized, cid=cid)
            ]
        else:
            matches = self._matching(normalized)
        if not matches:
            return [], {
                **details,
                "reason": "source_chemical_representation_not_verified",
            }
        if len({s.ref for s in matches}) == 1:
            details.update(self._record(matches[0], code), source_ref=matches[0].ref)
        return matches, details
