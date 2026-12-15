"""Read only the requested chemical records linked to a verified compound."""

import re
from dataclasses import replace
from functools import cache

from sabueso.mappings.molecule_identity import is_standard_inchikey, linked_records
from sabueso.tools.card.small_molecule import molecule_ref, single_molecule_card
from sabueso.tools.db import chebi, chembl, unichem

from .direct_query_protein import read_source
from .errors import SchemaError
from .molecular_properties import PROPERTIES, PropertyAnswer

RULE = "unichem_record_identity@1"


def _links(envelope, inchikey, source):
    # The low-level client keeps the first result and traces the original count.
    for acquisition in envelope.get("acquisition_trace", {}).get("records", ()):
        lookup = acquisition.get("identity_lookup") or {}
        if (
            acquisition["source"] == "UniChem"
            and lookup.get("returned_compound_count", 0) > 1
        ):
            return PropertyAnswer(
                status="ambiguous", reason="multiple_unichem_compounds"
            )
    record = envelope["record"]
    if not isinstance(record, dict) or record.get("standardInchiKey") != inchikey:
        return PropertyAnswer(status="unassigned", reason="unichem_identity_unverified")
    rows = record.get("sources")
    if not isinstance(rows, list) or not all(
        isinstance(row, dict) and isinstance(row.get("shortName"), str) for row in rows
    ):
        return PropertyAnswer(status="unavailable", reason="invalid_unichem_links")
    namespace = source.lower()
    if any(row["shortName"] == namespace and not row.get("compoundId") for row in rows):
        return PropertyAnswer(status="unavailable", reason="invalid_unichem_identifier")
    ids = linked_records(record)[namespace]
    if source == "ChEBI":
        ids = [f"CHEBI:{number}" for number in ids]
    pattern = r"CHEBI:[1-9][0-9]*" if source == "ChEBI" else r"CHEMBL[1-9][0-9]*"
    if any(not re.fullmatch(pattern, identifier) for identifier in ids):
        return PropertyAnswer(status="unavailable", reason="invalid_unichem_identifier")
    return ids


def _matches_record(source, identifier, entry):
    if source == "ChEMBL":
        return entry.get("molecule_chembl_id") == identifier
    data = entry["data"]
    primary = data.get("chebi_accession")
    if not isinstance(primary, str) or not re.fullmatch(r"CHEBI:[1-9][0-9]*", primary):
        return False
    if data.get("id") is not None and f"CHEBI:{data['id']}" != primary:
        return False
    if entry.get("primary") not in (None, primary):
        return False
    if primary == identifier:
        return True
    # ChEBI can explicitly redirect a secondary accession to its primary entry.
    secondary = data.get("secondary_ids")
    return (
        entry.get("primary") == primary
        and isinstance(secondary, list)
        and identifier in secondary
    )


def _target(envelope, identifier, inchikey):
    source = envelope["source"]
    payload = envelope["record"]
    collection = "molecules" if source == "ChEMBL" else "compounds"
    found, missing = payload[collection], payload["missing"]
    if not found and missing == [identifier]:
        return PropertyAnswer(status="unavailable", reason="linked_record_missing")
    if missing != [] or not isinstance(found, dict) or set(found) != {identifier}:
        return PropertyAnswer(
            status="unavailable", reason="inconsistent_linked_response"
        )
    if not _matches_record(source, identifier, found[identifier]):
        return PropertyAnswer(status="unassigned", reason="linked_identifier_mismatch")
    records = {
        **payload,
        "retrieved_at": envelope["retrieved_at"],
        "version": envelope["version"],
    }
    card = single_molecule_card(**{source.lower(): records})
    if card.id != molecule_ref(inchikey):
        return PropertyAnswer(status="unassigned", reason="linked_inchikey_mismatch")
    return card


def _read(source, function, *args, **options):
    """Keep a malformed source response local to the affected columns."""
    try:
        return read_source(function, *args, **options)
    except (SchemaError, KeyError, AttributeError, TypeError, ValueError) as exc:
        return PropertyAnswer(
            status="unavailable",
            reason="invalid_linked_record",
            coverage=[{"source": source, "reason": str(exc)}],
        )


class LinkedCompounds:
    """Cache identity links and source-specific Cards for one direct query."""

    def __init__(self, unichem_client, chembl_client, chebi_client):
        readers = {
            "ChEMBL": (chembl.get_molecules, chembl_client),
            "ChEBI": (chebi.get_compounds, chebi_client),
        }

        @cache
        def links(inchikey):
            return _read(
                "UniChem", unichem.get_compound, inchikey, client=unichem_client
            )

        @cache
        def target(inchikey, source):
            link = {"rule": RULE, "source": source, "inchikey": inchikey}
            envelope = links(inchikey)
            if isinstance(envelope, PropertyAnswer):
                return envelope, link
            link["unichem"] = envelope
            ids = _links(envelope, inchikey, source)
            if isinstance(ids, PropertyAnswer):
                return ids, link
            link["identifiers"] = ids
            if not ids:
                return PropertyAnswer(
                    status="not_stated", reason="unichem_link_not_stated"
                ), link
            if len(ids) > 1:
                return PropertyAnswer(
                    status="ambiguous", reason="multiple_unichem_links"
                ), link
            reader, client = readers[source]
            record = _read(source, reader, ids, client=client)
            if isinstance(record, PropertyAnswer):
                return record, link
            link["entry"] = record
            result = _read(source, _target, record, ids[0], inchikey)
            if not isinstance(result, PropertyAnswer):
                link["source_ref"] = result.pinned_ref()
            return result, link

        self._target = target

    def read(self, definition, compound_card, pin):
        anchor = PROPERTIES["inchikey"].reader(compound_card, pin, cite=True)
        if not is_standard_inchikey(anchor.value) or not anchor.sources:
            return PropertyAnswer(
                status="unassigned",
                reason="pubchem_inchikey_unverified"
                if compound_card.get("identifiers.pubchem")
                else "ccd_inchikey_unverified",
            )
        result, link = self._target(anchor.value, definition.linked_source)
        if isinstance(result, PropertyAnswer):
            answer = result
        else:
            answer = definition.reader(result, link["source_ref"], cite=True)
        ids = [source.assertion_id for source in anchor.sources]
        return replace(
            answer, binding={"chemical_link": {**link, "anchor_assertion_ids": ids}}
        )
