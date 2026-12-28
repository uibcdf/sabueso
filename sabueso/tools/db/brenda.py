"""BRENDA enzyme descriptions, roles, compound structures and supplied synonyms."""

from __future__ import annotations

import hashlib
from copy import deepcopy
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode

from smonitor import signal

from sabueso._private.argdigest import arg_digest
from sabueso.core.errors import ConnectorError
from sabueso.core.snapshot import canonical_json, digest
from sabueso.core.source_acquisition import (
    _terminal,
    acquisition,
    capture_acquisitions,
    missing_fixture,
)
from sabueso.mappings.brenda import (
    COMPOUND_LIMIT,
    MODULATOR_LIMIT,
    URL,
    compound_query,
    modulator_query,
    response_query,
    validate_compound,
    validate_enzyme_class,
    validate_modulators,
    validate_synonyms,
)
from sabueso.tools.db._brenda_synonyms import (
    SnapshotBrendaSynonymClient,
    build_synonym_index,
    configured_synonym_client,
)
from sabueso.tools.db._http import stamp, urlopen
from sabueso.tools.db._record import online, source_record
from sabueso.tools.source_snapshot import _json, load_source_snapshot

__all__ = [
    "FixtureBrendaClient",
    "OnlineBrendaClient",
    "SnapshotBrendaClient",
    "SnapshotBrendaSynonymClient",
    "build_synonym_index",
    "get_compound",
    "get_enzyme_class",
    "get_modulators",
    "get_synonyms",
]


def _summarize(result, query, fixture, requests):
    if isinstance(result, Exception):
        return {"outcome": _terminal(result, fixture, requests)}
    if "compound_id" in query:
        rows = validate_compound(result["record"], query["compound_id"])
        limit = COMPOUND_LIMIT
        revision = "native_compound_revision_unstated"
        basis = "native_SPARQL_compound_response"
        coverage = "exact_compound_structure_links_and_standard_descriptors"
    elif "accession" in query:
        rows = validate_modulators(result["record"], query["accession"])
        limit = MODULATOR_LIMIT
        revision = "native_modulator_revision_unstated"
        basis = "native_SPARQL_modulator_response"
        coverage = "accession_role_bindings_and_shared_references"
    else:
        rows = validate_enzyme_class(result["record"], query["identifier"])
        limit = len(rows)
        revision = "native_selected_fields_do_not_state_prototype_dataset_or_EC_record_revision"
        basis = "native_SPARQL_EC_class_response"
        coverage = "all_received_solutions_for_one_exact_EC_four_fields; kinetics_and_proteins_unqueried"
    out = {
        "outcome": "received" if rows else "not_found",
        "count": min(limit, len(rows)),
        "retrieved_at": result.get("retrieved_at"),
        "source_version": {"value": None, "basis": revision},
        "response_identity": {
            "basis": basis,
            "hash": digest(canonical_json(result["record"])),
        },
        "coverage": coverage,
        "truncated": len(rows) > limit,
    }
    if "snapshot_receipt" in result:
        out.update(
            access="supplied_file",
            snapshot_receipt=deepcopy(result["snapshot_receipt"]),
        )
    return out


class OnlineBrendaClient:
    def __init__(self, timeout=30.0):
        self.timeout = timeout

    @acquisition("BRENDA", "enzyme_class", summarize=_summarize)
    def enzyme_class(self, identifier):
        return self._read(response_query(identifier), identifier, validate_enzyme_class)

    @acquisition("BRENDA", "modulators", summarize=_summarize)
    def modulators(self, accession):
        return self._read(modulator_query(accession), accession, validate_modulators)

    @acquisition("BRENDA", "compound", summarize=_summarize)
    def compound(self, compound_id):
        return self._read(compound_query(compound_id), compound_id, validate_compound)

    def _read(self, query, identifier, validate):
        url = URL + "?" + urlencode({"query": query["sparql"], "format": "json"})
        retrieval = stamp("BRENDA")
        try:
            with urlopen(url, timeout=self.timeout, expect_json=True) as response:
                raw = response.read()
                payload = _json(raw.decode("utf-8"))
        except (HTTPError, URLError, OSError, UnicodeError, ValueError) as error:
            if isinstance(error, HTTPError):
                error.close()
            raise ConnectorError(f"BRENDA SPARQL access failed: {error}") from error
        validate(payload, identifier)
        return {
            "record": payload,
            "retrieved_at": retrieval.value,
            "version": None,
            "download_sha256": hashlib.sha256(raw).hexdigest(),
        }


class SnapshotBrendaClient:
    def __init__(self, path, *, source_metadata, expected_sha256=None):
        self.path = path
        self.source_metadata = deepcopy(source_metadata)
        self.expected_sha256 = expected_sha256

    @acquisition("BRENDA", "enzyme_class", fixture=True, summarize=_summarize)
    def enzyme_class(self, identifier):
        return self._read(
            "enzyme_class",
            response_query(identifier),
            identifier,
            validate_enzyme_class,
        )

    @acquisition("BRENDA", "modulators", fixture=True, summarize=_summarize)
    def modulators(self, accession):
        return self._read(
            "modulators", modulator_query(accession), accession, validate_modulators
        )

    @acquisition("BRENDA", "compound", fixture=True, summarize=_summarize)
    def compound(self, compound_id):
        return self._read(
            "compound", compound_query(compound_id), compound_id, validate_compound
        )

    def _read(self, kind, query, identifier, validate):
        try:
            result = load_source_snapshot(
                self.path,
                source_metadata=self.source_metadata,
                expected_sha256=self.expected_sha256,
            )
        except OSError as error:
            raise missing_fixture(
                f"BRENDA snapshot is unavailable: {self.path}"
            ) from error
        if (
            result["source"] != "BRENDA"
            or result["kind"] != kind
            or result["query"] != query
            or result["version"] is not None
        ):
            raise ConnectorError(
                "Supplied BRENDA source/kind/query/revision differ from request."
            )
        validate(result["record"], identifier)
        return result


class FixtureBrendaClient:
    def __init__(self, directory="temp_data", retrieved_at=None):
        self.directory = Path(directory) / "brenda"
        self.retrieved_at = retrieved_at

    def compound(self, compound_id):
        query = compound_query(compound_id)
        return SnapshotBrendaClient(
            self.directory / f"compound__{compound_id}.json",
            source_metadata={
                "source": "BRENDA",
                "kind": "compound",
                "query": query,
                "retrieved_at": self.retrieved_at,
            },
        ).compound(compound_id)

    def modulators(self, accession):
        query = modulator_query(accession)
        return SnapshotBrendaClient(
            self.directory / f"modulators__{accession}.json",
            source_metadata={
                "source": "BRENDA",
                "kind": "modulators",
                "query": query,
                "retrieved_at": self.retrieved_at,
            },
        ).modulators(accession)

    def enzyme_class(self, identifier):
        return SnapshotBrendaClient(
            self.directory / f"enzyme_class__{identifier}.json",
            source_metadata={
                "source": "BRENDA",
                "kind": "enzyme_class",
                "query": response_query(identifier),
                "retrieved_at": self.retrieved_at,
            },
        ).enzyme_class(identifier)


@signal(tags=["api", "source"])
@arg_digest()
@capture_acquisitions
def get_enzyme_class(identifier, client=None, skip_digestion=False):
    """Receive one exact EC class's label, systematic name and description.

    Native RDF terms and missing OPTIONAL bindings survive. Empty solutions
    are received no-match, not absent activity. Prototype revision is unknown;
    no kinetics, protein assignment, linked acquisition or card enrichment.
    """
    query = response_query(identifier)
    result = online(client, OnlineBrendaClient).enzyme_class(identifier)
    return _envelope(result, "enzyme_class", query, validate_enzyme_class, identifier)


@signal(tags=["api", "source"])
@arg_digest()
@capture_acquisitions
def get_modulators(accession, client=None, skip_digestion=False):
    """Read BRENDA inhibitor and activator links for an exact UniProt accession.

    References are shared between the enzyme and role resources. The response
    retains the extra solution used to flag a cut at 1,000 bindings. Use
    sabueso.mappings.brenda.map_modulators to project the retained scope.
    """
    query = modulator_query(accession)
    lookup = getattr(online(client, OnlineBrendaClient), "modulators", None)
    if not callable(lookup):
        raise ConnectorError("The supplied BRENDA client does not read modulators.")
    return _envelope(
        lookup(accession), "modulators", query, validate_modulators, accession
    )


@signal(tags=["api", "source"])
@arg_digest()
@capture_acquisitions
def get_compound(identifier, client=None, skip_digestion=False):
    """Read the structure links, InChIs and keys of one exact BRENDA compound ID.

    Supply the numeric ID as a string. Rows without descriptors and the extra
    row detecting a cut at 100 solutions survive. This does not look up a
    protein, match a name or assign a role to a specific structure.
    """
    query = compound_query(identifier)
    lookup = getattr(online(client, OnlineBrendaClient), "compound", None)
    if not callable(lookup):
        raise ConnectorError("The supplied BRENDA client does not read compounds.")
    return _envelope(
        lookup(identifier), "compound", query, validate_compound, identifier
    )


def _envelope(result, kind, query, validate, identifier):
    if (
        not isinstance(result, dict)
        or result.get("version") is not None
        or any(
            k in result and result[k] != value
            for k, value in {
                "source": "BRENDA",
                "kind": kind,
                "query": query,
            }.items()
        )
    ):
        raise ConnectorError(
            "BRENDA client response/query/revision/cut is unsupported."
        )
    rows = validate(result.get("record"), identifier)
    limit = {"modulators": MODULATOR_LIMIT, "compound": COMPOUND_LIMIT}.get(kind)
    cut = limit is not None and len(rows) > limit
    if result.get("truncated", cut) is not cut:
        raise ConnectorError("BRENDA client cut differs from the response.")
    envelope = source_record(
        "BRENDA",
        kind,
        query,
        result.get("retrieved_at"),
        None,
        deepcopy(result["record"]),
        truncated=cut,
    )
    for key in ("snapshot_receipt", "download_sha256"):
        if key in result:
            envelope[key] = deepcopy(result[key])
    return envelope


@signal(tags=["api", "source"])
@arg_digest()
@capture_acquisitions
def get_synonyms(name, *, client=None, skip_digestion=False):
    """Read exact BRENDA synonym matches and their linked protein and reference rows."""
    source = client if client is not None else configured_synonym_client()
    if source is None:
        raise ConnectorError(
            "Supply a BRENDA synonym client or set SABUESO_BRENDA_SYNONYM_INDEX."
        )
    lookup = getattr(source, "synonyms", None)
    if not callable(lookup):
        raise ConnectorError("The supplied BRENDA client does not read synonyms.")
    result = lookup(name)
    validate_synonyms(result, name)
    return deepcopy(result)
