"""Check chemical representations before reading reported compound properties."""

from dataclasses import replace
from functools import cache

from sabueso.mappings.base import get_in
from sabueso.tools.db import pdb_ccd, pubchem
from sabueso.tools.db._mirror import client_for

from .compound_recognition import (
    CHEMICAL_RULE,
    ccd_representation,
    graph_matches,
    identity_support,
    normalized_smiles,
    pubchem_representation,
)
from .compound_tables import TABLES, missing_reason, shared_readings
from .deposited_compounds import match_component
from .direct_query_links import LinkedCompounds
from .direct_query_protein import read_source
from .errors import ConnectorError, SchemaError, StorageError
from .molecular_properties import CCD_PROPERTIES, PROPERTIES, PropertyAnswer
from .solubility import SOLUBILITY_FIELDS, shared_rows


def _compound_record(read, normalized, cid):
    binding = (
        {"rule": CHEMICAL_RULE, "normalized_smiles": normalized} if normalized else {}
    )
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
    if not identity_support(f"pubchem:{cid}", card):
        return PropertyAnswer(
            status="unassigned", reason="pubchem_identity_unverified"
        ), binding
    if normalized is not None:
        evidence = pubchem_representation(card)
        if not graph_matches(evidence, normalized):
            return PropertyAnswer(
                status="unassigned",
                reason="source_chemical_representation_not_verified",
            ), binding
        binding.update(evidence)
    return card, binding


def compound_reader(pubchem_client):
    """Share source reads, identity checks and failures within one lookup."""

    @cache
    def read(method, identifier):
        return read_source(method, identifier, client=pubchem_client)

    @cache
    def record(normalized, cid):
        result = read_source(_compound_record, read, normalized, cid)
        return (result, {}) if isinstance(result, PropertyAnswer) else result

    return record


class CompoundLookup:
    """Verify a chemical form once and share the record across requested fields."""

    def __init__(
        self,
        keys,
        pubchem_client,
        bigsoldb_client,
        filters,
        *,
        partition_client,
        sampl7_client,
        openadmet_client,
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
        self.tables = shared_readings(
            partition_client=partition_client,
            sampl7_client=sampl7_client,
            openadmet_client=openadmet_client,
        )
        self.tables["bigsoldb_client"] = shared_rows(bigsoldb_client)
        for key in TABLES.keys() & set(self.keys):
            if self.tables[PROPERTIES[key].client_option] is None:
                self.missing[key] = PropertyAnswer(
                    status="not_queried", reason=missing_reason(key)
                )

        self._record = compound_reader(pubchem_client)
        self._answers = {}

    @property
    def needed(self):
        return len(self.missing) < len(self.keys)

    def unresolved(self, answer, details):
        return {
            key: replace(self.missing.get(key, answer), binding=details)
            for key in self.keys
        }

    def properties(self, text, details, cid=None, *, expected_id=None):
        if not self.needed:
            return {
                key: replace(answer, binding=details)
                for key, answer in self.missing.items()
            }
        normalized = details.get("normalized_smiles")
        if normalized is None and text is not None:
            normalized = normalized_smiles(text)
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
        if expected_id and expected_id != card.id:
            return self.unresolved(
                PropertyAnswer(
                    status="ambiguous", reason="conflicting_compound_identities"
                ),
                binding,
            )
        if cid is not None:
            binding["assignment_source_assertion_ids"] = identity_support(
                f"pubchem:{cid}", card
            )
        return self._read_card(card, binding)

    def assigned_component(
        self, code, text, details, read, *, declaration=None, cid=None
    ):
        """Read a declared CCD component without a second identity search."""
        from sabueso.tools.card.small_molecule import build_molecule_cards

        record = read(pdb_ccd.get_components, (code,))
        if isinstance(record, PropertyAnswer):
            return self.unresolved(record, details)
        binding = {**details, "ccd": record}
        component = (record["record"]["components"] or {}).get(code)
        if component is None:
            return self.unresolved(
                PropertyAnswer(status="not_stated", reason="ccd_component_not_found"),
                binding,
            )
        cards, _ = build_molecule_cards(
            ccd={
                "components": {code: component},
                "retrieved_at": record["retrieved_at"],
            }
        )
        card = next(iter(cards.values()), None)
        support = identity_support(f"pdb.ligand:{code}", card) if card else ()
        if not support:
            return self.unresolved(
                PropertyAnswer(status="unassigned", reason="ccd_identity_unverified"),
                binding,
            )
        binding["source_ref"] = card.pinned_ref()
        if declaration is not None:
            evidence = ccd_representation(card, code)
            match = match_component(card, evidence, declaration)
            if not match:
                return self.unresolved(
                    PropertyAnswer(
                        status="unassigned",
                        reason="deposited_component_structure_unverified",
                    ),
                    binding,
                )
            binding.update(
                rule=match["rule"],
                deposited_component=match,
                source_assertion_ids=list(support),
                component_ref=card.pinned_ref(),
                component_source_assertion_ids=list(support),
            )
            if cid:
                return self.properties(
                    evidence["source_smiles"], binding, cid, expected_id=card.id
                )
            if not details["assignment"]:
                # A separate lookup may fail. Preserve every requested field
                # supported by the deposited component itself.
                if set(self.keys).difference(CCD_PROPERTIES, self.missing):
                    extra = self.properties(
                        evidence["source_smiles"], binding, expected_id=card.id
                    )
                    local = self._read_card(card, binding, keys=CCD_PROPERTIES)
                    return {**extra, **local}
                return self._read_card(card, binding)
        binding["assignment_source_assertion_ids"] = support
        if text is not None:
            evidence = ccd_representation(card, code)
            if not graph_matches(
                evidence, details.get("normalized_smiles") or normalized_smiles(text)
            ):
                return self.unresolved(
                    PropertyAnswer(
                        status="unassigned",
                        reason="source_chemical_representation_not_verified",
                    ),
                    binding,
                )
            binding.update(evidence)
        return self._read_card(card, binding)

    def _read_card(self, card, binding, *, keys=None):
        pin = binding["source_ref"]
        column = {}
        for key in self.keys:
            if keys is not None and key not in keys:
                continue
            if key in self.missing:
                column[key] = replace(self.missing[key], binding=binding)
                continue
            if (pin, key) not in self._answers:
                definition = PROPERTIES[key]
                if definition.linked_source:
                    answer = self.linked.read(definition, card, pin)
                else:
                    options = {}
                    if definition.client_option in self.tables:
                        options["client"] = self.tables[definition.client_option]
                        options["conditions"] = self.filters.get(key)
                    answer = definition.reader(card, pin, cite=True, **options)
                self._answers[pin, key] = answer
            answer = self._answers[pin, key]
            column[key] = replace(answer, binding={**binding, **(answer.binding or {})})
        return column
