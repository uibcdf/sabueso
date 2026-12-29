"""Source-bound recognition shared by direct, captured and inventory reads."""

import re
from inspect import signature

from depdigest import dep_digest

CHEMICAL_RULE = "pubchem_isomeric_graph_ordinary_hydrogen@1"
COPY_RULE = "compound_copy_recognition@1"
COMPOUND_TYPES = ("small molecule", "small_molecule", "unknown", None)
NAMED_COMPOUND_TYPES = ("ion", "lipid")


def compound_requested(kind, assignment, declaration):
    """Ions and lipids need a named source before entering the compound path."""
    return kind in COMPOUND_TYPES or (
        kind in NAMED_COMPOUND_TYPES
        and (assignment is not None or declaration is not None)
    )


@dep_digest("rdkit")
def normalized_smiles(text):
    """Use MolSysMT's isomeric round trip to compare source representations."""
    from smonitor.integrations import FormatError

    from .molecular_query_native import provider

    if not isinstance(text, str) or not text.strip():
        return None
    msm = provider()
    from molsysmt.form import string_smiles

    # Older readers folded ordinary H when parsing. Atom-preserving readers
    # expose that projection explicitly. Never strip hydrogen from the text.
    reader = msm.form.load_converter(string_smiles, "to_rdkit_Mol")
    options = {"remove_hs": True} if "remove_hs" in signature(reader).parameters else {}

    def canonical(value):
        molecule = msm.convert("smiles:" + value, to_form="rdkit.Mol", **options)
        return msm.convert(molecule, to_form="string:smiles").removeprefix("smiles:")

    try:
        encoded = canonical(text)
        # Atom maps label a particular record. Remove labels only on the
        # serialized molecule, then let the provider choose the traversal again.
        unlabelled = re.sub(r":[0-9]+(?=\])", "", encoded)
        return (canonical(unlabelled) if unlabelled != encoded else encoded) or None
    except FormatError:
        return None


def ligand_smiles(system, msm, atoms):
    ligand = msm.convert(system, selection=atoms, to_form="rdkit.Mol")
    return msm.convert(ligand, to_form="string:smiles").removeprefix("smiles:")


def broken_connectivity(chemistry):
    return bool(chemistry.get("crossing_bonds") or chemistry.get("invalid_bonds"))


def _bond_evidence(chemistry):
    """Require producer evidence on the entire incident bond axis."""
    indices = chemistry["bond_indices"]
    explicit = ["explicit"] * len(indices)
    basis = chemistry.get("covalent_multiplicity_basis", [])
    if (
        "rdkit_perceived" in basis
        or "inferred" in chemistry.get("covalent_multiplicity_origins", ())
        or len(chemistry["bond_orders"]) != len(indices)
        or len(chemistry["bond_order_origins"]) != len(indices)
    ):
        return None
    if (
        chemistry["bond_order_status"] in {"present", "empty"}
        and chemistry["bond_order_origins"] == explicit
    ):
        return "bond_order"
    # The integer orders can have gaps at aromatic bonds. A covalent
    # subset alone cannot establish the graph of a mixed bond selection.
    values = chemistry["covalent_multiplicity"]
    if (
        chemistry.get("readiness_rule_version") != 2
        or chemistry["field_status"]["covalent_multiplicity"] != "present"
        or chemistry.get("covalent_multiplicity_indices") != indices
        or chemistry.get("covalent_multiplicity_origins") != explicit
        or len(basis) != len(indices)
        or len(values) != len(indices)
        or "smiles_aromatic" not in basis
    ):
        return None
    for i, (source, value) in enumerate(zip(basis, values, strict=True)):
        if source == "smiles_aromatic":
            if value != "aromatic":
                return None
        elif (
            source not in {"smiles_default", "smiles_explicit", "bond_order"}
            or chemistry["bond_order_origins"][i] != "explicit"
            or chemistry["bond_orders"][i] != value
        ):
            return None
    return "covalent_multiplicity"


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
        "readiness_rule_version": report.get("rule_version"),
        "bond_evidence_rule": "native_bond_evidence@1",
        "field_status": {
            name: field["status"] for name, field in report["fields"].items()
        },
    }
    if "basis" in multiplicity:
        chemistry["covalent_multiplicity_indices"] = multiplicity["indices"].tolist()
        chemistry["covalent_multiplicity_origins"] = multiplicity["origin"].tolist()
        chemistry["covalent_multiplicity_basis"] = multiplicity["basis"].tolist()
    chemistry["bond_evidence"] = _bond_evidence(chemistry)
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


def compound_assignment(assignment, *, captured=False):
    """Admit provider identifiers and, within a capture, its exact Card anchor."""
    from sabueso.mappings.molecule_identity import is_standard_inchikey

    if assignment is None:
        return None, None, None
    identifier = assignment["identifier"].strip()
    cid, code = pubchem_cid(identifier), ccd_code(identifier)
    if cid or code:
        return cid, code, None
    prefix, _, value = identifier.partition(":")
    if captured and prefix.lower() == "inchikey" and is_standard_inchikey(value):
        return None, None, None
    return None, None, "unsupported_compound_assignment"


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
        if (
            not isinstance(text, str)
            or not text
            or (claim.get("chem_comp") or {}).get("id") != code
            or descriptor.get("InChIKey") != card.id.split(":")[-1]
        ):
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


def _card_codes(card):
    if not (card.id or "").startswith("sabueso:small_molecule:inchikey:"):
        return set()
    anchor = card.id.split(":", 2)[2]
    return {
        code
        for link in card.relationships("same_as", object_ref=anchor)
        if (code := ccd_code(link["subject_ref"]))
    }


def has_definition(card, code):
    return any(
        "ccd_definition" in card.source_assertion_store.get(ref)["asserted_value"]
        for ref in identity_support(f"pdb.ligand:{code}", card)
    )


def definition_codes(cards):
    """Return only CCD codes with an independent definition in this capture."""
    for card in cards:
        for code in _card_codes(card):
            if has_definition(card, code):
                yield code


def captured_representation(card):
    """Use only agreeing, independently supported graphs from the pinned Card."""
    if not (card.id or "").startswith("sabueso:small_molecule:inchikey:"):
        return None
    codes = _card_codes(card)
    records = [pubchem_representation(card)]
    records.extend(ccd_representation(card, code) for code in sorted(codes))
    verified = [r for r in records if r]
    if not verified:
        return None
    if len(verified) == 1:
        return verified[0]
    graphs = {r["normalized_smiles"] for r in verified}
    return {
        "rule": "agreeing_source_graphs@1",
        "normalized_smiles": verified[0]["normalized_smiles"]
        if len(graphs) == 1
        else None,
        **(
            {"reason": "conflicting_source_chemical_representations"}
            if len(graphs) > 1
            else {}
        ),
        "representations": verified,
        **{
            field: list(dict.fromkeys(ref for r in verified for ref in r[field]))
            for field in ("source_assertion_ids", "identity_assertion_ids")
        },
    }


def native_graph(msm, system, index, *, render=True, candidate=False):
    """Inspect one copy. Only an inventory can request a tentative projection."""
    check = {
        "molecule_index": index,
        "input_smiles": None,
        "normalized_smiles": None,
        "chemistry": {},
        "chemical_check": None,
    }
    (atoms,) = msm.get(system, element="molecule", selection=[index], atom_index=True)
    if not atoms:
        return {**check, "chemical_check": "missing_atom_membership"}
    structures = [0] if msm.get(system, n_structures=True) else "all"
    chemistry, incomplete = ligand_chemistry(
        system, msm, atoms, structure_indices=structures
    )
    check["chemistry"] = chemistry
    if (
        incomplete
        or chemistry["bond_evidence"] is None
        or chemistry["field_status"]["formal_charge"] != "present"
    ):
        check["chemical_check"] = "insufficient_chemical_state"
        if incomplete or not candidate:
            return check
    if not render:
        return check
    try:
        text = ligand_smiles(system, msm, atoms)
    except (ValueError, TypeError, RuntimeError, NotImplementedError) as exc:
        return {
            **check,
            "chemical_check": f"chemical_representation_unavailable:{type(exc).__name__}",
        }
    normalized = normalized_smiles(text)
    if not normalized:
        return {**check, "chemical_check": "invalid_smiles"}
    if check["chemical_check"]:
        check["candidate_smiles"] = normalized
    else:
        check.update(input_smiles=text, normalized_smiles=normalized)
    return check


def assess_copy(check, *, declaration=None, assigned=False):
    """Choose the available identity check before consulting any compound source."""
    check = {**check, "recognition_rule": COPY_RULE}
    gap = check["chemical_check"]
    if not gap and check["normalized_smiles"]:
        return {**check, "recognition_basis": "native_graph"}
    if gap == "insufficient_chemical_state" and declaration:
        if declaration.get("reason"):
            return {
                **check,
                "recognition_basis": "unresolved",
                "reason": declaration["reason"],
                "component_rejection": declaration,
            }
        if not broken_connectivity(check["chemistry"]):
            return {
                **check,
                "recognition_basis": "deposited_component",
                "deposited_component": declaration,
            }
    if (
        assigned
        and gap not in ("invalid_smiles", "missing_atom_membership")
        and not broken_connectivity(check["chemistry"])
    ):
        return {**check, "recognition_basis": "explicit_assignment"}
    return {
        **check,
        "recognition_basis": "unresolved",
        "reason": gap or "compound_lookup_not_requested",
    }


class CapturedCompounds:
    """Index only supported chemical representations within this capture."""

    def __init__(self, subjects):
        self.compounds = [
            s
            for s in subjects
            if s.kind == "small_molecule"
            and (s.value.id or "").startswith("sabueso:small_molecule:inchikey:")
        ]
        self._representations = {}
        self._by_graph = None
        self._conflicts = {}

    def _record(self, subject, code=None, cid=None):
        key = subject.ref, code, cid
        if key not in self._representations:
            if code:
                record = ccd_representation(subject.value, code)
            elif cid:
                record = pubchem_representation(subject.value)
            else:
                record = captured_representation(subject.value)
            self._representations[key] = record
        return self._representations[key]

    def _matching(self, normalized):
        if self._by_graph is None:
            self._by_graph = {}
            for subject in self.compounds:
                record = self._record(subject)
                if record and record.get("reason"):
                    for part in record["representations"]:
                        pins = self._conflicts.setdefault(part["normalized_smiles"], {})
                        pins[subject.ref] = record
                elif record:
                    self._by_graph.setdefault(record["normalized_smiles"], []).append(
                        subject
                    )
        return self._by_graph.get(normalized, []), self._conflicts.get(normalized)

    def _deposited(self, declaration, candidates, constrained, code, details):
        from .deposited_compounds import match_component

        component = declaration["component_id"]
        linked = [
            subject
            for subject in self.compounds
            if identity_support(f"pdb.ligand:{component}", subject.value)
        ]
        if constrained:
            common = [subject for subject in linked if subject in candidates]
            if (code and code != component) or (linked and not common):
                union = {s.position: s for s in (*candidates, *linked)}
                return list(union.values()), {
                    **details,
                    "reason": "conflicting_assignments",
                }
            linked = common
        if not linked:
            return [], {**details, "reason": "deposited_component_not_captured"}
        for subject in linked:
            record = self._record(subject)
            if record and record.get("reason"):
                return [], {
                    **details,
                    "reason": record["reason"],
                    "chemical_conflicts": {subject.ref: record},
                }
            match = match_component(subject.value, record, declaration)
            if not match:
                return [], {
                    **details,
                    "reason": "deposited_component_structure_unverified",
                }
        if len({s.ref for s in linked}) == 1:
            details.update(
                rule=match["rule"],
                deposited_component=match,
                source_ref=linked[0].ref,
                source_assertion_ids=self._record(linked[0])["source_assertion_ids"],
            )
        return linked, details

    def resolve(
        self,
        scope,
        system,
        index,
        candidates,
        *,
        assignment,
        retained,
        declaration=None,
    ):
        """Verify each copy against the selected source. Never replace an assignment."""
        cid, code, problem = compound_assignment(assignment, captured=True)
        if problem:
            return [], {"reason": problem}
        constrained = assignment is not None or retained
        if constrained and declaration is None:
            if not candidates or not all(
                s.kind == "small_molecule" for s in candidates
            ):
                return candidates, {}
        elif not self.compounds:
            return [], {}
        details = assess_copy(
            native_graph(scope.msm, system, index),
            declaration=declaration,
            assigned=assignment is not None,
        )
        if details.get("reason"):
            return [], details
        if "deposited_component" in details:
            return self._deposited(declaration, candidates, constrained, code, details)
        if details["recognition_basis"] == "explicit_assignment":
            return candidates, details
        normalized = details["normalized_smiles"]
        if constrained:
            if not candidates:
                return [], details
            if len({s.ref for s in candidates}) > 1:
                return candidates, details
            record = self._record(candidates[0], code, cid)
            conflicts = (
                {candidates[0].ref: record} if record and record.get("reason") else {}
            )
            matches = candidates if graph_matches(record, normalized, cid=cid) else []
        else:
            matches, conflicts = self._matching(normalized)
        if conflicts:
            return [], {
                **details,
                "reason": "conflicting_source_chemical_representations",
                "chemical_conflicts": conflicts,
            }
        if not matches:
            return [], {
                **details,
                "reason": "source_chemical_representation_not_verified",
            }
        if len({s.ref for s in matches}) == 1:
            details.update(
                self._record(matches[0], code, cid), source_ref=matches[0].ref
            )
        return matches, details
