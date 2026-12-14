"""Check chemical representations before reading reported compound properties."""

from dataclasses import replace
from functools import cache

from depdigest import dep_digest

from sabueso.mappings.base import get_in
from sabueso.tools.db import pdb_ccd, pubchem
from sabueso.tools.db._mirror import client_for
from sabueso.tools.deck.entity_inventory import _ligand_chemistry

from .direct_query_links import LinkedCompounds
from .direct_query_protein import read_source
from .errors import ConnectorError, SchemaError, StorageError
from .molecular_properties import PROPERTIES, PropertyAnswer
from .solubility import SOLUBILITY_FIELDS, shared_rows

CHEMICAL_RULE = "pubchem_isomeric_graph_ordinary_hydrogen@1"


@dep_digest("rdkit")
def normalized_smiles(text):
    from rdkit import Chem

    parser = Chem.SmilesParserParams()
    parser.removeHs = False
    molecule = Chem.MolFromSmiles(text, parser)
    if molecule is None or not molecule.GetNumAtoms():
        return None
    removal = Chem.RemoveHsParameters()
    removal.removeIsotopes = False
    removal.removeAndTrackIsotopes = False
    removal.removeHydrides = False
    removal.removeDefiningBondStereo = False
    removal.removeWithWedgedBond = False
    removal.removeWithQuery = False
    for atom in molecule.GetAtoms():
        atom.SetAtomMapNum(0)
    return Chem.MolToSmiles(Chem.RemoveHs(molecule, removal), isomericSmiles=True)


def native_smiles(scope, system, index):
    msm = scope.msm
    (atoms,) = msm.get(system, element="molecule", selection=[index], atom_index=True)
    if not atoms:
        return None, {}, "missing_atom_membership"
    structures = [0] if msm.get(system, n_structures=True) else "all"
    chemistry, incomplete = _ligand_chemistry(
        system, msm, atoms, structure_indices=structures
    )
    if (
        incomplete
        or set(chemistry["bond_order_origins"]) - {"explicit"}
        or chemistry["field_status"]["formal_charge"] != "present"
    ):
        return None, chemistry, "insufficient_chemical_state"
    try:
        ligand = msm.convert(system, selection=atoms, to_form="rdkit.Mol")
        smiles = msm.convert(ligand, to_form="string:smiles").removeprefix("smiles:")
    except (ValueError, TypeError, RuntimeError, NotImplementedError) as exc:
        return (
            None,
            chemistry,
            f"chemical_representation_unavailable:{type(exc).__name__}",
        )
    return smiles, chemistry, None


def ccd_structure(read, declaration):
    """Read the Chemical Component Dictionary's depiction of a deposited code."""
    code = declaration["component_id"]
    record = read(pdb_ccd.get_components, (code,))
    if isinstance(record, PropertyAnswer):
        return record, {}
    component = (record["record"]["components"] or {}).get(code) or {}
    metadata = component.get("chem_comp") or {}
    recorded_formula = " ".join((metadata.get("formula") or "").split())
    deposit_formula = " ".join((declaration["formula"] or "").split())
    text = (component.get("rcsb_chem_comp_descriptor") or {}).get("SMILES_stereo")
    if (
        metadata.get("id") != code
        or not text
        or (
            recorded_formula and deposit_formula and recorded_formula != deposit_formula
        )
    ):
        return PropertyAnswer(
            status="unassigned", reason="deposited_component_structure_unverified"
        ), {"ccd": record}
    return text, {"ccd": record}


def _compound_record(read, normalized, cid):
    binding = {"rule": CHEMICAL_RULE, "normalized_smiles": normalized}
    if cid is None:
        match = read(pubchem.get_structure_match, normalized)
        if isinstance(match, PropertyAnswer):
            return match, binding
        binding["structure_match"] = match
        cids = tuple(dict.fromkeys(str(cid) for cid in match["record"]["cids"]))
        if len(cids) != 1 or match["record"]["fault"]:
            return PropertyAnswer(
                status="ambiguous" if len(cids) > 1 else "unassigned",
                reason="compound_structure_match_not_unique",
            ), binding
        (cid,) = cids
    capture = read(pubchem.get_compound, cid)
    if isinstance(capture, PropertyAnswer):
        return capture, binding
    raw = capture["record"]
    tables = (
        get_in(raw, ["PropertyTable", "Properties"]),
        get_in(raw, ["PC_Compounds"]),
    )
    if sum(len(rows) for rows in tables if isinstance(rows, list)) > 1:
        return PropertyAnswer(
            status="ambiguous", reason="multiple_pubchem_compounds"
        ), {
            **binding,
            "compound": capture,
        }
    try:
        card = pubchem.create_compound_card_from_json(raw, capture["retrieved_at"])
    except SchemaError:
        return PropertyAnswer(
            status="unavailable", reason="pubchem_identity_unverified"
        ), {**binding, "compound": capture}
    identifier = card.get("identifiers.pubchem") or {}
    structure = card.get("identifiers.smiles") or {}
    if identifier.get("value") != cid:
        raise ConnectorError("PubChem compound did not declare the requested CID.")
    reference = structure.get("value")
    binding.update(
        cid=cid,
        source_smiles=reference,
        source_ref=card.pinned_ref(),
        source_assertion_ids=structure.get("source_assertion_ids") or [],
        compound=capture,
    )
    if normalized is not None and (
        not reference
        or not binding["source_assertion_ids"]
        or normalized != normalized_smiles(reference)
    ):
        return PropertyAnswer(
            status="unassigned", reason="source_chemical_representation_not_verified"
        ), binding
    return card, binding


class CompoundLookup:
    """Verify a chemical form once and share the record across requested fields."""

    def __init__(
        self,
        keys,
        pubchem_client,
        bigsoldb_client,
        filters,
        *,
        unichem_client,
        chembl_client,
        chebi_client,
    ):
        self.keys = tuple(
            key for key in keys if "small_molecule" in PROPERTIES[key].card_types
        )
        self.filters = filters
        self.linked = LinkedCompounds(unichem_client, chembl_client, chebi_client)
        self.missing = {}
        measurements = SOLUBILITY_FIELDS.intersection(self.keys)
        if measurements and bigsoldb_client is None:
            try:
                bigsoldb_client = client_for("bigsoldb")
            except (StorageError, OSError, ValueError) as exc:
                failure = PropertyAnswer(status="unavailable", reason=str(exc))
            else:
                failure = PropertyAnswer(
                    status="not_queried", reason="BigSolDB_not_configured"
                )
            if bigsoldb_client is None:
                self.missing = dict.fromkeys(measurements, failure)
        self.client = shared_rows(bigsoldb_client)

        @cache
        def read(method, identifier):
            return read_source(method, identifier, client=pubchem_client)

        @cache
        def record(normalized, cid):
            result = read_source(_compound_record, read, normalized, cid)
            return (result, {}) if isinstance(result, PropertyAnswer) else result

        self._record = record
        self._answers = {}

    @property
    def needed(self):
        return len(self.missing) < len(self.keys)

    def unresolved(self, answer, details):
        return {
            key: replace(self.missing.get(key, answer), binding=details)
            for key in self.keys
        }

    def properties(self, text, details, cid=None):
        if not self.needed:
            return {
                key: replace(answer, binding=details)
                for key, answer in self.missing.items()
            }
        normalized = normalized_smiles(text) if text is not None else None
        if normalized is None and (text is not None or cid is None):
            reason = (
                "invalid_smiles"
                if text is not None
                else "chemical_representation_unavailable"
            )
            return self.unresolved(
                PropertyAnswer(status="unassigned", reason=reason), details
            )
        card, verified = self._record(normalized, cid)
        binding = {**details, **verified}
        if isinstance(card, PropertyAnswer):
            return self.unresolved(card, binding)
        pin = verified["source_ref"]
        column = {}
        for key in self.keys:
            if key in self.missing:
                column[key] = replace(self.missing[key], binding=details)
                continue
            if (pin, key) not in self._answers:
                definition = PROPERTIES[key]
                if definition.linked_source:
                    answer = self.linked.read(definition, card, pin)
                else:
                    options = (
                        {"client": self.client, "conditions": self.filters}
                        if key in SOLUBILITY_FIELDS
                        else {}
                    )
                    answer = definition.reader(card, pin, cite=True, **options)
                self._answers[pin, key] = answer
            answer = self._answers[pin, key]
            column[key] = replace(answer, binding={**binding, **(answer.binding or {})})
        return column
